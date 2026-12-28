import { createHmac, timingSafeEqual } from "node:crypto";

import type { GatewayConfig, KelviqEnv } from "./config.js";

export function kelviqBaseUrl(env: KelviqEnv): string {
  return env === "production" ? "https://api.kelviq.com" : "https://sandboxapi.kelviq.com";
}

export interface KelviqSubscription {
  id: string;
  status: string;
  planIdentifier?: string;
  customerId?: string;
  cancelAtPeriodEnd: boolean;
  currentPeriodStart?: Date;
  currentPeriodEnd?: Date;
}

export interface KelviqSyncLookup {
  sub: KelviqSubscription | null;
  kelviqCustomerId: string | null;
  /** True ONLY when every required Kelviq HTTP lookup succeeded (2xx/404). */
  complete: boolean;
}

export interface WebhookVerifyResult {
  valid: boolean;
  reason?: string;
  diagnostics?: {
    sigLen: number;
    isHex: boolean;
    secretPrefix: string;
    secretLen: number;
    timestampSkewSec?: number;
  };
}

function parseDate(raw: unknown): Date | undefined {
  if (!raw) return undefined;
  if (typeof raw === "number") {
    const ms = raw > 1e12 ? raw : raw * 1000;
    const d = new Date(ms);
    return Number.isNaN(d.getTime()) ? undefined : d;
  }
  if (typeof raw === "string") {
    const d = new Date(raw);
    return Number.isNaN(d.getTime()) ? undefined : d;
  }
  return undefined;
}

function normalizeSubscription(raw: Record<string, unknown>): KelviqSubscription | null {
  const id = String(raw.id ?? raw.subscription_id ?? "").trim();
  if (!id) return null;
  const status = String(raw.status ?? "").trim().toLowerCase();
  const planObj = (raw.plan && typeof raw.plan === "object" ? raw.plan : null) as Record<string, unknown> | null;
  const planIdentifier = String(
    raw.plan_identifier ?? raw.planIdentifier ?? planObj?.identifier ?? planObj?.plan_identifier ?? ""
  ).trim() || undefined;
  const custObj = (raw.customer && typeof raw.customer === "object" ? raw.customer : null) as Record<string, unknown> | null;
  const customerId = String(raw.customer_id ?? custObj?.id ?? "").trim() || undefined;
  const cancelAtPeriodEnd = Boolean(raw.cancel_at_period_end ?? raw.cancelAtPeriodEnd ?? false);
  const currentPeriodStart = parseDate(
    raw.current_period_start ?? raw.currentPeriodStart ?? raw.started_at ?? raw.created_at
  );
  const currentPeriodEnd = parseDate(
    raw.current_period_end ?? raw.currentPeriodEnd ?? raw.next_billing_date ?? raw.renews_at ?? raw.ends_at
  );
  return {
    id,
    status,
    planIdentifier,
    customerId,
    cancelAtPeriodEnd,
    currentPeriodStart,
    currentPeriodEnd,
  };
}

export function isSubscriptionActive(sub: KelviqSubscription | null): boolean {
  if (!sub) return false;
  if (sub.cancelAtPeriodEnd) return false;
  return sub.status === "active" || sub.status === "trialing";
}

function extractResultsArray(payload: unknown): Record<string, unknown>[] {
  if (!payload || typeof payload !== "object") return [];
  const p = payload as Record<string, unknown>;
  // Kelviq uses Django REST Framework pagination: { count, next, previous, results: [...] }
  const arr = Array.isArray(p.results) ? p.results : Array.isArray(p.data) ? p.data : Array.isArray(payload) ? payload : [];
  return arr.filter((x): x is Record<string, unknown> => Boolean(x && typeof x === "object"));
}

/**
 * Verifies Kelviq Standard Webhooks signatures across v1,<base64> and v1,<hex>
 * digests and whsec_ secret candidates using timingSafeEqual.
 */
export function verifyKelviqWebhook(params: {
  rawBody: string;
  webhookId: string | undefined;
  webhookTimestamp: string | undefined;
  webhookSignature: string | undefined;
  secret: string;
  nowMs?: number;
  toleranceSec?: number;
}): WebhookVerifyResult {
  const { rawBody, webhookId, webhookTimestamp, webhookSignature, secret } = params;
  const nowSec = Math.floor((params.nowMs ?? Date.now()) / 1000);
  const tolerance = params.toleranceSec ?? 300;
  const secretPrefix = secret.slice(0, 6);
  const secretLen = secret.length;

  if (!secret) {
    return { valid: false, reason: "webhook_secret_unconfigured" };
  }
  if (!webhookId || !webhookTimestamp || !webhookSignature) {
    return {
      valid: false,
      reason: "missing_webhook_headers",
      diagnostics: { sigLen: webhookSignature?.length ?? 0, isHex: false, secretPrefix, secretLen },
    };
  }

  const ts = Number.parseInt(webhookTimestamp, 10);
  if (!Number.isFinite(ts)) {
    return { valid: false, reason: "invalid_timestamp" };
  }
  const skew = Math.abs(nowSec - ts);
  if (skew > tolerance) {
    return {
      valid: false,
      reason: "timestamp_out_of_tolerance",
      diagnostics: { sigLen: webhookSignature.length, isHex: false, secretPrefix, secretLen, timestampSkewSec: skew },
    };
  }

  const signedContent = `${webhookId}.${webhookTimestamp}.${rawBody}`;
  const secretCandidates: Buffer[] = [];
  if (secret.startsWith("whsec_")) {
    const stripped = secret.slice("whsec_".length);
    try {
      const decoded = Buffer.from(stripped, "base64");
      if (decoded.length > 0) secretCandidates.push(decoded);
    } catch {
      // Ignore invalid base64; UTF-8 fallbacks below still apply.
    }
    secretCandidates.push(Buffer.from(stripped, "utf8"));
  }
  secretCandidates.push(Buffer.from(secret, "utf8"));

  const tokens = webhookSignature.trim().split(/\s+/).filter(Boolean);
  let lastSigLen = 0;
  let lastIsHex = false;

  for (const token of tokens) {
    const commaIdx = token.indexOf(",");
    if (commaIdx <= 0) continue;
    const version = token.slice(0, commaIdx);
    const sig = token.slice(commaIdx + 1).trim();
    if (version !== "v1" || !sig) continue;

    lastSigLen = sig.length;
    lastIsHex = /^[0-9a-f]{64}$/i.test(sig);

    for (const keyBuf of secretCandidates) {
      const mac = createHmac("sha256", keyBuf).update(signedContent, "utf8").digest();
      const b64Expected = Buffer.from(mac.toString("base64"), "utf8");
      const b64Presented = Buffer.from(sig, "utf8");
      if (b64Expected.length === b64Presented.length && timingSafeEqual(b64Expected, b64Presented)) {
        return { valid: true };
      }

      if (lastIsHex) {
        const hexExpected = Buffer.from(mac.toString("hex"), "utf8");
        const hexPresented = Buffer.from(sig.toLowerCase(), "utf8");
        if (hexExpected.length === hexPresented.length && timingSafeEqual(hexExpected, hexPresented)) {
          return { valid: true };
        }
      }
    }
  }

  return {
    valid: false,
    reason: "signature_mismatch",
    diagnostics: { sigLen: lastSigLen, isHex: lastIsHex, secretPrefix, secretLen, timestampSkewSec: skew },
  };
}

function assertHttpRedirectUrl(raw: string, label: string): URL {
  let parsed: URL;
  try {
    parsed = new URL(raw);
  } catch {
    throw new Error(`Invalid ${label} URL returned by Kelviq`);
  }
  if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
    throw new Error(`Unsafe ${label} URL protocol: ${parsed.protocol}`);
  }
  return parsed;
}

export class KelviqClient {
  readonly baseUrl: string;
  readonly env: KelviqEnv;

  constructor(
    private readonly config: Pick<
      GatewayConfig,
      "kelviqEnv" | "kelviqServerApiKey" | "kelviqProPlanId" | "kelviqCheckoutUrl" | "appUrl"
    >,
    private readonly fetchImpl: typeof fetch = fetch
  ) {
    this.env = config.kelviqEnv;
    this.baseUrl = kelviqBaseUrl(config.kelviqEnv);
  }

  private async request(path: string, init: RequestInit = {}): Promise<Response> {
    if (!this.config.kelviqServerApiKey) {
      throw new Error(`Kelviq API key not configured (env=${this.env} host=${this.baseUrl})`);
    }
    const url = `${this.baseUrl}${path}`;
    const headers = new Headers(init.headers);
    headers.set("Authorization", `Bearer ${this.config.kelviqServerApiKey}`);
    headers.set("Accept", "application/json");
    if (init.body && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    return this.fetchImpl(url, { ...init, headers });
  }

  private formatError(status: number, body: string): Error {
    return new Error(
      `Kelviq API ${status} (env=${this.env} host=${this.baseUrl}): ${body.slice(0, 300)}`
    );
  }

  async createCheckout(user: { id: string; email: string; name?: string | null }): Promise<string> {
    if (!this.config.kelviqServerApiKey && this.config.kelviqCheckoutUrl) {
      const u = new URL(this.config.kelviqCheckoutUrl);
      u.searchParams.set("email", user.email);
      u.searchParams.set("customer_id", user.id);
      return u.toString();
    }

    const res = await this.request("/api/v1/checkout/", {
      method: "POST",
      body: JSON.stringify({
        planIdentifier: this.config.kelviqProPlanId,
        chargePeriod: "MONTHLY",
        customerId: user.id,
        customerEmail: user.email,
        customerName: user.name || user.email.split("@")[0] || "Customer",
        successUrl: `${this.config.appUrl}/?billing=success`,
        cancelUrl: `${this.config.appUrl}/?billing=canceled`,
        metadata: {
          userId: user.id,
          planIdentifier: this.config.kelviqProPlanId,
        },
      }),
    });

    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw this.formatError(res.status, text);
    }

    const data = (await res.json()) as Record<string, unknown>;
    const nested = (data.data && typeof data.data === "object" ? data.data : null) as Record<string, unknown> | null;
    const url = String(data.url ?? data.checkout_url ?? data.checkoutUrl ?? nested?.url ?? "").trim();
    if (!url) {
      throw new Error(`Kelviq checkout response missing url (env=${this.env} host=${this.baseUrl})`);
    }
    return assertHttpRedirectUrl(url, "checkout").toString();
  }

  /**
   * Verified contract: POST /api/v1/portal/session/ -> { token, email, customerPortalUrl }.
   * Appends ?token=<token> via URL() so the user lands pre-authenticated.
   */
  async createPortalSession(userId: string, kelviqCustomerId?: string | null): Promise<string> {
    const attempt = async (customerId: string): Promise<Response> =>
      this.request("/api/v1/portal/session/", {
        method: "POST",
        body: JSON.stringify({ customerId }),
      });

    let res = await attempt(userId);
    if (res.status === 404 && kelviqCustomerId && kelviqCustomerId !== userId) {
      res = await attempt(kelviqCustomerId);
    }
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw this.formatError(res.status, text);
    }

    const data = (await res.json()) as Record<string, unknown>;
    const portalBase = String(data.customerPortalUrl ?? data.customer_portal_url ?? data.url ?? "").trim();
    const token = String(data.token ?? "").trim();
    if (!portalBase) {
      throw new Error(`Kelviq portal response missing customerPortalUrl (env=${this.env} host=${this.baseUrl})`);
    }
    const finalUrl = assertHttpRedirectUrl(portalBase, "portal");
    if (token) {
      finalUrl.searchParams.set("token", token);
    }
    return finalUrl.toString();
  }

  /**
   * Pull-sync lookup via DRF paginated /api/v1/subscriptions/?customer_id=<id>,
   * with fallback to /api/v1/customers/?email=<email>.
   * Returns complete=false on ANY upstream 5xx/network error so callers never
   * revoke active credits on transient outages.
   */
  async findLiveSubscription(params: {
    userId: string;
    email: string;
    kelviqCustomerId?: string | null;
  }): Promise<KelviqSyncLookup> {
    const triedIds = new Set<string>();
    const candidateIds: string[] = [params.userId];
    if (params.kelviqCustomerId && params.kelviqCustomerId !== params.userId) {
      candidateIds.push(params.kelviqCustomerId);
    }

    let resolvedCustomerId: string | null = params.kelviqCustomerId ?? null;
    let complete = true;

    const querySubsFor = async (cid: string): Promise<KelviqSubscription[] | null> => {
      if (triedIds.has(cid)) return [];
      triedIds.add(cid);
      try {
        const res = await this.request(`/api/v1/subscriptions/?customer_id=${encodeURIComponent(cid)}`);
        if (res.status === 404) return [];
        if (!res.ok) {
          complete = false;
          return null;
        }
        const json = await res.json();
        return extractResultsArray(json)
          .map(normalizeSubscription)
          .filter((s): s is KelviqSubscription => s !== null);
      } catch {
        complete = false;
        return null;
      }
    };

    for (const cid of candidateIds) {
      const subs = await querySubsFor(cid);
      if (subs === null) return { sub: null, kelviqCustomerId: resolvedCustomerId, complete: false };
      const active = subs.find(isSubscriptionActive);
      if (active) {
        return { sub: active, kelviqCustomerId: active.customerId ?? resolvedCustomerId, complete: true };
      }
    }

    // Fallback: resolve Kelviq customer UUID by email, then check subscriptions.
    if (params.email) {
      try {
        const custRes = await this.request(`/api/v1/customers/?email=${encodeURIComponent(params.email)}`);
        if (custRes.status !== 404) {
          if (!custRes.ok) {
            return { sub: null, kelviqCustomerId: resolvedCustomerId, complete: false };
          }
          const custJson = await custRes.json();
          const customers = extractResultsArray(custJson);
          for (const cust of customers) {
            const kId = String(cust.id ?? "").trim();
            if (!kId) continue;
            resolvedCustomerId = resolvedCustomerId ?? kId;
            const subs = await querySubsFor(kId);
            if (subs === null) return { sub: null, kelviqCustomerId: resolvedCustomerId, complete: false };
            const active = subs.find(isSubscriptionActive);
            if (active) {
              return { sub: active, kelviqCustomerId: kId, complete: true };
            }
          }
        }
      } catch {
        return { sub: null, kelviqCustomerId: resolvedCustomerId, complete: false };
      }
    }

    return { sub: null, kelviqCustomerId: resolvedCustomerId, complete };
  }
}
