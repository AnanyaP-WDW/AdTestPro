import type { GatewayConfig } from "./config.js";
import type { CreditBalance, CreditLedger, LockablePool } from "./credits.js";
import { isSubscriptionActive, type KelviqClient } from "./kelviq.js";

export interface BillingAccount {
  userId: string;
  kelviqCustomerId: string | null;
  planId: string;
  status: string;
  currentPeriodEnd: Date | null;
}

export interface WebhookProcessResult {
  handled: boolean;
  duplicate?: boolean;
  unresolvedUser?: boolean;
  action?: string;
}

export interface SyncResult {
  synced: boolean;
  throttled?: boolean;
  active: boolean;
  complete: boolean;
  planId: string;
  status: string;
  balance: CreditBalance;
}

const MAX_BG_SYNC_MAP_SIZE = 5000;
const BG_SYNC_COOLDOWN_MS = 60_000;
const FORCE_SYNC_COOLDOWN_MS = 2_000;
const ACTION_COOLDOWN_MS = 3_000;

function utcDay(date: Date): string {
  return date.toISOString().slice(0, 10);
}

function defaultPeriodEnd(from: Date = new Date()): Date {
  return new Date(from.getTime() + 31 * 86_400_000);
}

function parseDate(raw: unknown): Date | null {
  if (!raw) return null;
  if (typeof raw === "number") {
    const ms = raw > 1e12 ? raw : raw * 1000;
    const d = new Date(ms);
    return Number.isNaN(d.getTime()) ? null : d;
  }
  if (typeof raw === "string") {
    const d = new Date(raw);
    return Number.isNaN(d.getTime()) ? null : d;
  }
  return null;
}

function asObj(val: unknown): Record<string, unknown> {
  return val && typeof val === "object" ? (val as Record<string, unknown>) : {};
}

export class BillingService {
  private readonly lastBgSyncMs = new Map<string, number>();
  private readonly lastForceSyncMs = new Map<string, number>();
  private readonly lastActionMs = new Map<string, number>();

  private checkActionCooldown(userId: string): boolean {
    const nowMs = this.nowFn().getTime();
    const last = this.lastActionMs.get(userId) ?? 0;
    if (nowMs - last < ACTION_COOLDOWN_MS) return false;
    if (this.lastActionMs.size >= MAX_BG_SYNC_MAP_SIZE) this.lastActionMs.clear();
    this.lastActionMs.set(userId, nowMs);
    return true;
  }

  constructor(
    private readonly pool: LockablePool,
    private readonly ledger: CreditLedger,
    private readonly kelviq: KelviqClient,
    private readonly config: Pick<GatewayConfig, "proMonthlyCredits" | "kelviqProPlanId">,
    private readonly nowFn: () => Date = () => new Date()
  ) {}

  async getAccount(userId: string): Promise<BillingAccount> {
    const res = await this.pool.query<{
      user_id: string;
      kelviq_customer_id: string | null;
      plan_id: string;
      status: string;
      current_period_end: Date | string | null;
    }>(
      `SELECT user_id, kelviq_customer_id, plan_id, status, current_period_end
       FROM billing_accounts
       WHERE user_id = $1`,
      [userId]
    );
    const row = res.rows[0];
    if (!row) {
      return {
        userId,
        kelviqCustomerId: null,
        planId: "free",
        status: "none",
        currentPeriodEnd: null,
      };
    }
    return {
      userId: row.user_id,
      kelviqCustomerId: row.kelviq_customer_id,
      planId: row.plan_id,
      status: row.status,
      currentPeriodEnd: row.current_period_end ? new Date(row.current_period_end) : null,
    };
  }

  private async upsertAccount(params: {
    userId: string;
    kelviqCustomerId?: string | null;
    planId: string;
    status: string;
    currentPeriodEnd?: Date | null;
  }): Promise<void> {
    await this.pool.query(
      `INSERT INTO billing_accounts (user_id, kelviq_customer_id, plan_id, status, current_period_end, updated_at)
       VALUES ($1, $2, $3, $4, $5, now())
       ON CONFLICT (user_id) DO UPDATE SET
         kelviq_customer_id = COALESCE(EXCLUDED.kelviq_customer_id, billing_accounts.kelviq_customer_id),
         plan_id = EXCLUDED.plan_id,
         status = EXCLUDED.status,
         current_period_end = EXCLUDED.current_period_end,
         updated_at = now()`,
      [
        params.userId,
        params.kelviqCustomerId ?? null,
        params.planId,
        params.status,
        params.currentPeriodEnd ? params.currentPeriodEnd.toISOString() : null,
      ]
    );
  }

  private async verifyUserExists(candidateId: string): Promise<string | null> {
    const trimmed = candidateId.trim();
    if (!trimmed) return null;
    const res = await this.pool.query<{ id: string }>(
      `SELECT id FROM "user" WHERE id = $1`,
      [trimmed]
    );
    return res.rows[0]?.id ?? null;
  }

  /**
   * Resolves Better Auth user.id from a real Kelviq webhook payload in priority order:
   * 1) metadata.userId
   * 2) customer.customer_id / customer.external_id / external_customer_id
   * 3) billing_accounts.kelviq_customer_id
   * 4) "user" lookup by id or LOWER(email)
   * Always validates FK existence against "user" before returning.
   */
  async resolveWebhookUser(payload: Record<string, unknown>): Promise<{
    userId: string | null;
    kelviqCustomerId: string | null;
  }> {
    const data = asObj(payload.data);
    const obj = Object.keys(asObj(data.object)).length > 0 ? asObj(data.object) : data;
    const metadata = asObj(obj.metadata ?? data.metadata ?? payload.metadata);
    const customer = asObj(obj.customer);
    const subscription = asObj(obj.subscription);

    const kelviqCustomerId =
      String(customer.id ?? obj.customer_id ?? subscription.customer_id ?? "").trim() || null;

    // 1. metadata.userId
    const metaUserId = String(metadata.userId ?? metadata.user_id ?? "").trim();
    if (metaUserId) {
      const verified = await this.verifyUserExists(metaUserId);
      if (verified) return { userId: verified, kelviqCustomerId };
    }

    // 2. customer.customer_id / external_id (Kelviq puts YOUR customerId inside customer.customer_id!)
    const extCandidates = [
      customer.customer_id,
      customer.external_id,
      customer.externalId,
      obj.external_customer_id,
      obj.externalCustomerId,
      obj.customer_id,
    ]
      .map((v) => String(v ?? "").trim())
      .filter(Boolean);

    for (const cid of extCandidates) {
      const verified = await this.verifyUserExists(cid);
      if (verified) return { userId: verified, kelviqCustomerId };
    }

    // 3. billing_accounts.kelviq_customer_id
    if (kelviqCustomerId) {
      const acc = await this.pool.query<{ user_id: string }>(
        `SELECT user_id FROM billing_accounts WHERE kelviq_customer_id = $1 LIMIT 1`,
        [kelviqCustomerId]
      );
      if (acc.rows[0]?.user_id) {
        const verified = await this.verifyUserExists(acc.rows[0].user_id);
        if (verified) return { userId: verified, kelviqCustomerId };
      }
    }

    // 4. Email lookup
    const email = String(customer.email ?? obj.customer_email ?? obj.email ?? "").trim();
    if (email) {
      const u = await this.pool.query<{ id: string }>(
        `SELECT id FROM "user" WHERE LOWER(email) = LOWER($1) LIMIT 1`,
        [email]
      );
      if (u.rows[0]?.id) return { userId: u.rows[0].id, kelviqCustomerId };
    }

    return { userId: null, kelviqCustomerId };
  }

  private async recordBillingEventOnce(eventId: string, eventType: string): Promise<boolean> {
    const res = await this.pool.query<{ event_id: string }>(
      `INSERT INTO billing_events (event_id, event_type)
       VALUES ($1, $2)
       ON CONFLICT (event_id) DO NOTHING
       RETURNING event_id`,
      [eventId, eventType]
    );
    return res.rows.length > 0;
  }

  /**
   * Processes a verified Kelviq webhook event.
   * CRITICAL Lesson #12: Resolves & FK-verifies userId BEFORE recording billing_events
   * so retries from Kelviq Dashboard are never swallowed as duplicate:true.
   */
  async handleWebhookEvent(payload: Record<string, unknown>): Promise<WebhookProcessResult> {
    const eventId = String(payload.id ?? payload.event_id ?? "").trim();
    const eventType = String(payload.type ?? payload.event_type ?? "").trim().toLowerCase();
    if (!eventId || !eventType) {
      return { handled: false, action: "missing_event_fields" };
    }

    const { userId, kelviqCustomerId } = await this.resolveWebhookUser(payload);
    if (!userId) {
      // Do NOT record billing_events yet — allow retry once user/mapping resolves.
      return { handled: false, unresolvedUser: true, action: "unresolved_user" };
    }

    const isNew = await this.recordBillingEventOnce(eventId, eventType);
    if (!isNew) {
      return { handled: true, duplicate: true, action: "duplicate" };
    }

    const data = asObj(payload.data);
    const obj = Object.keys(asObj(data.object)).length > 0 ? asObj(data.object) : data;
    const subObj = asObj(obj.subscription);
    const subId = String(
      (eventType.startsWith("subscription.") ? obj.id : "") ||
        obj.subscription_id ||
        subObj.id ||
        ""
    ).trim();
    const status = String(obj.status ?? subObj.status ?? "").trim().toLowerCase();
    const cancelAtPeriodEnd = Boolean(
      obj.cancel_at_period_end ?? obj.cancelAtPeriodEnd ?? subObj.cancel_at_period_end ?? false
    );
    const now = this.nowFn();
    const periodStart =
      parseDate(obj.current_period_start ?? subObj.current_period_start ?? obj.started_at) ?? now;
    const periodEnd =
      parseDate(
        obj.current_period_end ??
          subObj.current_period_end ??
          obj.next_billing_date ??
          obj.renews_at
      ) ?? defaultPeriodEnd(periodStart);

    // Cancellation / refund / revocation events
    const isCancelOrRefund =
      eventType === "subscription.cancelled" ||
      eventType === "subscription.canceled" ||
      eventType === "order.refunded" ||
      (eventType === "subscription.updated" &&
        (cancelAtPeriodEnd || ["canceled", "cancelled", "expired", "unpaid"].includes(status)));

    if (isCancelOrRefund) {
      await this.upsertAccount({
        userId,
        kelviqCustomerId,
        planId: "free",
        status: eventType === "order.refunded" ? "refunded" : "canceled",
        currentPeriodEnd: null,
      });
      await this.ledger.revokeMonthlyCycles(userId);
      return { handled: true, action: "revoked_monthly" };
    }

    if (eventType === "invoice.payment_failed" || eventType === "subscription.paused") {
      const existing = await this.getAccount(userId);
      await this.upsertAccount({
        userId,
        kelviqCustomerId,
        planId: existing.planId,
        status: eventType === "subscription.paused" ? "paused" : "past_due",
        currentPeriodEnd: existing.currentPeriodEnd,
      });
      return { handled: true, action: "status_updated" };
    }

    // Activation / renewal events
    const isActivationOrRenewal =
      eventType === "checkout.completed" ||
      eventType === "subscription.created" ||
      eventType === "subscription.resumed" ||
      eventType === "invoice.paid" ||
      (eventType === "subscription.updated" && (status === "active" || status === "trialing"));

    if (isActivationOrRenewal) {
      await this.upsertAccount({
        userId,
        kelviqCustomerId,
        planId: "pro",
        status: "active",
        currentPeriodEnd: periodEnd,
      });

      // Lesson #13: Atomic 24h dedupe inside the per-user advisory lock so simultaneous
      // checkout.completed / subscription.created / invoice.paid / sync events can never
      // race or wipe spent credits. Cancellation sets expires_at = now(), so same-day
      // cancel -> re-subscribe still grants cleanly.
      const cycleKey = subId ? `sub:${subId}:${utcDay(periodStart)}` : `ev:${eventId}`;
      const grantRes = await this.ledger.grantMonthlyCycle(
        userId,
        this.config.proMonthlyCredits,
        periodEnd,
        cycleKey,
        { dedupeWithinHours: 24 }
      );
      if (grantRes.dedupedRecent) {
        return { handled: true, action: "deduped_recent_monthly" };
      }
      return { handled: true, action: subId ? "granted_monthly" : "granted_monthly_fallback" };
    }

    return { handled: true, action: "ignored_event_type" };
  }

  /**
   * Pull-syncs subscription state from Kelviq into billing_accounts + credit ledger.
   * Refuses to revoke active credits when any upstream lookup fails (complete === false).
   */
  async syncAccountFromKelviq(
    user: { id: string; email: string; emailVerified?: boolean },
    opts: { force?: boolean } = {}
  ): Promise<SyncResult> {
    const nowMs = this.nowFn().getTime();
    if (opts.force) {
      const lastForce = this.lastForceSyncMs.get(user.id) ?? 0;
      if (nowMs - lastForce < FORCE_SYNC_COOLDOWN_MS) {
        const acc = await this.getAccount(user.id);
        const balance = await this.ledger.getBalance(user.id);
        return {
          synced: false,
          throttled: true,
          active: acc.planId === "pro" && acc.status === "active",
          complete: true,
          planId: acc.planId,
          status: acc.status,
          balance,
        };
      }
      if (this.lastForceSyncMs.size >= MAX_BG_SYNC_MAP_SIZE) {
        this.lastForceSyncMs.clear();
      }
      this.lastForceSyncMs.set(user.id, nowMs);
    } else {
      const last = this.lastBgSyncMs.get(user.id) ?? 0;
      if (nowMs - last < BG_SYNC_COOLDOWN_MS) {
        const acc = await this.getAccount(user.id);
        const balance = await this.ledger.getBalance(user.id);
        return {
          synced: false,
          throttled: true,
          active: acc.planId === "pro" && acc.status === "active",
          complete: true,
          planId: acc.planId,
          status: acc.status,
          balance,
        };
      }
    }

    // Lesson #18: keep cooldown map strictly bounded.
    if (this.lastBgSyncMs.size >= MAX_BG_SYNC_MAP_SIZE) {
      this.lastBgSyncMs.clear();
    }
    this.lastBgSyncMs.set(user.id, nowMs);

    const existing = await this.getAccount(user.id);
    // Only allow Kelviq email-fallback lookup for verified email addresses.
    const lookup = await this.kelviq.findLiveSubscription({
      userId: user.id,
      email: user.emailVerified === false ? "" : user.email,
      kelviqCustomerId: existing.kelviqCustomerId,
    });

    if (lookup.sub && isSubscriptionActive(lookup.sub)) {
      const now = this.nowFn();
      const start = lookup.sub.currentPeriodStart ?? now;
      const end = lookup.sub.currentPeriodEnd ?? defaultPeriodEnd(start);
      await this.upsertAccount({
        userId: user.id,
        kelviqCustomerId: lookup.kelviqCustomerId,
        planId: "pro",
        status: "active",
        currentPeriodEnd: end,
      });
      const cycleKey = `sub:${lookup.sub.id}:${utcDay(start)}`;
      await this.ledger.grantMonthlyCycle(
        user.id,
        this.config.proMonthlyCredits,
        end,
        cycleKey,
        { dedupeWithinHours: 24 }
      );
      const balance = await this.ledger.getBalance(user.id);
      return {
        synced: true,
        active: true,
        complete: true,
        planId: "pro",
        status: "active",
        balance,
      };
    }

    // Lesson #15: NEVER revoke credits on transient upstream error!
    if (!lookup.complete) {
      const balance = await this.ledger.getBalance(user.id);
      return {
        synced: false,
        active: existing.planId === "pro" && existing.status === "active",
        complete: false,
        planId: existing.planId,
        status: existing.status,
        balance,
      };
    }

    // Confirmed clean 200 OK with no live subscription -> revoke monthly credits if previously active.
    if (existing.planId === "pro" || existing.status === "active") {
      await this.upsertAccount({
        userId: user.id,
        kelviqCustomerId: lookup.kelviqCustomerId,
        planId: "free",
        status: "canceled",
        currentPeriodEnd: null,
      });
      await this.ledger.revokeMonthlyCycles(user.id);
    }

    const balance = await this.ledger.getBalance(user.id);
    return {
      synced: true,
      active: false,
      complete: true,
      planId: "free",
      status: existing.status === "none" ? "none" : "canceled",
      balance,
    };
  }

  /**
   * Pre-checkout double-billing guard (Lesson #17): syncs first and returns
   * { alreadyActive: true } if user already has an active Pro subscription.
   */
  async createCheckoutForUser(user: {
    id: string;
    email: string;
    name?: string | null;
    emailVerified?: boolean;
  }): Promise<{ alreadyActive: true } | { alreadyActive: false; url: string }> {
    if (!this.checkActionCooldown(`checkout:${user.id}`)) {
      throw new Error("rate_limited");
    }
    const sync = await this.syncAccountFromKelviq(user, { force: true });
    if (sync.active) {
      return { alreadyActive: true };
    }
    const url = await this.kelviq.createCheckout(user);
    return { alreadyActive: false, url };
  }

  async createPortalForUser(userId: string): Promise<string> {
    if (!this.checkActionCooldown(`portal:${userId}`)) {
      throw new Error("rate_limited");
    }
    const acc = await this.getAccount(userId);
    return this.kelviq.createPortalSession(userId, acc.kelviqCustomerId);
  }
}
