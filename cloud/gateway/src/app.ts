import { Hono } from "hono";

import { renderAuthPage, renderResetPasswordPage } from "./auth-pages.js";
import type { BillingService } from "./billing.js";
import type { GatewayConfig } from "./config.js";
import type { CreditLedger } from "./credits.js";
import { verifyKelviqWebhook } from "./kelviq.js";
import {
  isSameOriginRequest,
  proxyToEngine,
  sanitizeNextPath,
  signCloudUserHeader,
} from "./proxy.js";

export interface SessionUser {
  id: string;
  email: string;
  name?: string | null;
  emailVerified: boolean;
}

export interface AuthFacade {
  handler: (req: Request) => Promise<Response>;
  getSessionUser: (headers: Headers) => Promise<SessionUser | null>;
}

const AUTH_PAGE_CSP =
  "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";

export function createPublicApp(deps: {
  config: GatewayConfig;
  auth: AuthFacade;
  ledger: CreditLedger;
  billing: BillingService;
  fetchImpl?: typeof fetch;
}): Hono {
  const { config, auth, ledger, billing, fetchImpl } = deps;
  const app = new Hono();

  // 0. Never proxy /internal/* through the public port
  app.all("/internal/*", (c) => {
    c.header("Cache-Control", "no-store");
    return c.json({ error: "not_found" }, 404);
  });

  // 1. Healthcheck (unauthenticated for Docker / Coolify probes)
  app.get("/api/health", (c) => {
    c.header("Cache-Control", "no-store");
    return c.json({ ok: true });
  });

const MAX_WEBHOOK_BYTES = 256 * 1024;

  // 2. Kelviq MoR Webhooks (raw body read BEFORE JSON.parse, signature-verified)
  app.post("/api/webhooks/kelviq", async (c) => {
    c.header("Cache-Control", "no-store");
    const contentLength = Number.parseInt(c.req.header("content-length") || "", 10);
    if (Number.isFinite(contentLength) && contentLength > MAX_WEBHOOK_BYTES) {
      return c.json({ error: "payload_too_large" }, 413);
    }
    const rawBuf = new Uint8Array(await c.req.arrayBuffer());
    if (rawBuf.byteLength > MAX_WEBHOOK_BYTES) {
      return c.json({ error: "payload_too_large" }, 413);
    }
    const rawBody = new TextDecoder("utf-8").decode(rawBuf);
    const verified = verifyKelviqWebhook({
      rawBody,
      webhookId: c.req.header("webhook-id"),
      webhookTimestamp: c.req.header("webhook-timestamp"),
      webhookSignature: c.req.header("webhook-signature"),
      secret: config.kelviqWebhookSecret,
    });

    if (!verified.valid) {
      console.warn(
        "[adtestpro-cloud] kelviq webhook rejected reason=%s diag=%j",
        verified.reason,
        verified.diagnostics ?? {}
      );
      return c.json({ error: verified.reason || "invalid_signature" }, 401);
    }

    let payload: Record<string, unknown>;
    try {
      payload = JSON.parse(rawBody) as Record<string, unknown>;
    } catch {
      return c.json({ error: "invalid_json" }, 400);
    }

    const result = await billing.handleWebhookEvent(payload);
    if (result.unresolvedUser) {
      console.warn("[adtestpro-cloud] kelviq webhook unresolved user event=%s", payload.id);
      return c.json({ ok: false, reason: "unresolved_user" }, 202);
    }
    return c.json({ ok: true, ...result }, 200);
  });

  // 3. Better Auth endpoints (/api/auth/*)
  app.all("/api/auth/*", async (c) => {
    if (!isSameOriginRequest(c.req.raw, config.appUrl)) {
      return c.json({ error: "cross_origin_refused" }, 403);
    }
    const resp = await auth.handler(c.req.raw);
    const headers = new Headers(resp.headers);
    headers.set("cache-control", "no-store");
    return new Response(resp.body, {
      status: resp.status,
      statusText: resp.statusText,
      headers,
    });
  });

  // 4. Static assets needed by both /auth pages and the main app
  app.get("/static/*", async (c) => {
    return proxyToEngine(c.req.raw, { engineUrl: config.engineUrl, appUrl: config.appUrl, fetchImpl });
  });

  // 5. SSR Auth pages (/auth, /auth/reset-password)
  app.get("/auth", async (c) => {
    const user = await auth.getSessionUser(c.req.raw.headers);
    const next = sanitizeNextPath(c.req.query("next"));
    if (user) {
      return c.redirect(next, 302);
    }
    c.header("Cache-Control", "no-store");
    c.header("Content-Security-Policy", AUTH_PAGE_CSP);
    c.header("X-Frame-Options", "DENY");
    c.header("X-Content-Type-Options", "nosniff");
    c.header("Referrer-Policy", "no-referrer");
    return c.html(
      renderAuthPage({
        next,
        trialCredits: config.trialCredits,
        initialMode: c.req.query("mode"),
      })
    );
  });

  app.get("/auth/reset-password", (c) => {
    c.header("Cache-Control", "no-store");
    c.header("Content-Security-Policy", AUTH_PAGE_CSP);
    c.header("X-Frame-Options", "DENY");
    c.header("X-Content-Type-Options", "nosniff");
    c.header("Referrer-Policy", "no-referrer");
    return c.html(renderResetPasswordPage());
  });

  // 6. Authenticated Cloud Account & Billing APIs
  app.get("/api/me", async (c) => {
    c.header("Cache-Control", "no-store");
    const user = await auth.getSessionUser(c.req.raw.headers);
    if (!user) return c.json({ error: "unauthorized" }, 401);

    const [account, balance] = await Promise.all([
      billing.getAccount(user.id),
      ledger.getBalance(user.id),
    ]);
    return c.json({
      user: {
        id: user.id,
        email: user.email,
        name: user.name ?? "",
        emailVerified: user.emailVerified,
      },
      billing: {
        planId: account.planId,
        status: account.status,
        isPro: account.planId === "pro" && account.status === "active",
        currentPeriodEnd: account.currentPeriodEnd ? account.currentPeriodEnd.toISOString() : null,
      },
      credits: balance,
      trialCredits: config.trialCredits,
    });
  });

  app.post("/api/billing/checkout", async (c) => {
    c.header("Cache-Control", "no-store");
    if (!isSameOriginRequest(c.req.raw, config.appUrl)) {
      return c.json({ error: "cross_origin_refused" }, 403);
    }
    const user = await auth.getSessionUser(c.req.raw.headers);
    if (!user) return c.json({ error: "unauthorized" }, 401);
    if (!user.emailVerified) {
      return c.json({ error: "email_unverified", message: "Verify your email before upgrading." }, 403);
    }
    try {
      const res = await billing.createCheckoutForUser(user);
      return c.json(res);
    } catch (err) {
      if (err instanceof Error && err.message === "rate_limited") {
        return c.json({ error: "rate_limited", message: "Please wait a moment before retrying." }, 429);
      }
      console.error("[adtestpro-cloud] checkout error:", err);
      return c.json({ error: "billing_unavailable" }, 502);
    }
  });

  app.post("/api/billing/portal", async (c) => {
    c.header("Cache-Control", "no-store");
    if (!isSameOriginRequest(c.req.raw, config.appUrl)) {
      return c.json({ error: "cross_origin_refused" }, 403);
    }
    const user = await auth.getSessionUser(c.req.raw.headers);
    if (!user) return c.json({ error: "unauthorized" }, 401);
    if (!user.emailVerified) {
      return c.json({ error: "email_unverified", message: "Verify your email first." }, 403);
    }
    try {
      const url = await billing.createPortalForUser(user.id);
      return c.json({ url });
    } catch (err) {
      if (err instanceof Error && err.message === "rate_limited") {
        return c.json({ error: "rate_limited", message: "Please wait a moment before retrying." }, 429);
      }
      console.error("[adtestpro-cloud] portal error:", err);
      return c.json({ error: "portal_unavailable" }, 502);
    }
  });

  app.post("/api/billing/sync", async (c) => {
    c.header("Cache-Control", "no-store");
    if (!isSameOriginRequest(c.req.raw, config.appUrl)) {
      return c.json({ error: "cross_origin_refused" }, 403);
    }
    const user = await auth.getSessionUser(c.req.raw.headers);
    if (!user) return c.json({ error: "unauthorized" }, 401);
    const body = await c.req.json<{ force?: boolean }>().catch(() => ({} as { force?: boolean }));
    const res = await billing.syncAccountFromKelviq(user, { force: Boolean(body?.force) });
    return c.json(res);
  });

  // 7. Catch-all authenticated streaming reverse proxy -> adtestpro-engine
  app.all("*", async (c) => {
    const reqUrl = new URL(c.req.url);
    const path = reqUrl.pathname;

    if (!isSameOriginRequest(c.req.raw, config.appUrl)) {
      return c.json({ error: "cross_origin_refused" }, 403);
    }

    const user = await auth.getSessionUser(c.req.raw.headers);
    if (!user) {
      if (path.startsWith("/api/")) {
        c.header("Cache-Control", "no-store");
        return c.json({ error: "unauthorized" }, 401);
      }
      const next = sanitizeNextPath(`${path}${reqUrl.search}`);
      return c.redirect(`/auth?next=${encodeURIComponent(next)}`, 302);
    }

    const [account, balance] = await Promise.all([
      billing.getAccount(user.id),
      ledger.getBalance(user.id),
    ]);

    const signed = signCloudUserHeader(
      {
        uid: user.id,
        email: user.email,
        name: user.name ?? "",
        emailVerified: user.emailVerified,
        plan: account.planId,
        status: account.status,
        creditsMonthly: balance.monthly,
        creditsPermanent: balance.permanent,
        ts: Math.floor(Date.now() / 1000),
      },
      config.internalProxySecret
    );

    return proxyToEngine(c.req.raw, {
      engineUrl: config.engineUrl,
      appUrl: config.appUrl,
      signedUserHeader: signed,
      fetchImpl,
    });
  });

  return app;
}
