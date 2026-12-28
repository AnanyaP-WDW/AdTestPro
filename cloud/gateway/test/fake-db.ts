import type { PoolClient, QueryResult, QueryResultRow } from "pg";

import type { LockablePool } from "../src/credits.js";

export interface FakeUser {
  id: string;
  email: string;
  name: string;
  emailVerified: boolean;
}

export interface FakeGrant {
  id: number;
  user_id: string;
  kind: "trial" | "sub_cycle" | "pack" | "admin";
  initial_amount: number;
  remaining: number;
  source_event_id: string | null;
  expires_at: Date | null;
  created_at: Date;
}

export interface FakeCreditEvent {
  id: number;
  user_id: string;
  grant_id: number | null;
  run_id: string | null;
  delta: number;
  reason: string;
  created_at: Date;
}

export interface FakeCreditRun {
  run_id: string;
  user_id: string;
  kind: string;
  credits_cost: number;
  status: "reserved" | "settled" | "refunded";
  created_at: Date;
  updated_at: Date;
}

export interface FakeBillingAccount {
  user_id: string;
  kelviq_customer_id: string | null;
  plan_id: string;
  status: string;
  current_period_end: Date | null;
  updated_at: Date;
}

export interface FakeBillingEvent {
  event_id: string;
  event_type: string;
  received_at: Date;
}

/**
 * Deterministic in-memory fake PostgreSQL pool implementing the exact SQL queries
 * used by CreditLedger and BillingService, including per-user advisory locks and
 * simulated wall-clock time for expiry/same-day-resubscribe tests.
 */
export class FakePgPool implements LockablePool {
  now: Date = new Date("2026-12-28T12:00:00.000Z");
  users = new Map<string, FakeUser>();
  grants: FakeGrant[] = [];
  events: FakeCreditEvent[] = [];
  runs = new Map<string, FakeCreditRun>();
  billingAccounts = new Map<string, FakeBillingAccount>();
  billingEvents = new Map<string, FakeBillingEvent>();

  private nextGrantId = 1;
  private nextEventId = 1;
  private lockChains = new Map<string, Promise<void>>();

  addUser(user: Partial<FakeUser> & { id: string; email: string }): FakeUser {
    const full: FakeUser = {
      id: user.id,
      email: user.email,
      name: user.name ?? "Test User",
      emailVerified: user.emailVerified ?? true,
    };
    this.users.set(full.id, full);
    return full;
  }

  advanceMs(ms: number): void {
    this.now = new Date(this.now.getTime() + ms);
  }

  private async acquireAdvisoryLock(userId: string): Promise<() => void> {
    const prev = this.lockChains.get(userId) ?? Promise.resolve();
    let release!: () => void;
    const next = new Promise<void>((resolve) => {
      release = resolve;
    });
    this.lockChains.set(userId, prev.then(() => next));
    await prev;
    return release;
  }

  async connect(): Promise<PoolClient> {
    let releaseLock: (() => void) | null = null;
    const self = this;

    const client = {
      async query<R extends QueryResultRow = QueryResultRow>(
        text: string,
        values: unknown[] = []
      ): Promise<QueryResult<R>> {
        const sql = text.replace(/\s+/g, " ").trim();
        if (sql === "BEGIN") return emptyResult();
        if (sql === "COMMIT" || sql === "ROLLBACK") {
          if (releaseLock) {
            releaseLock();
            releaseLock = null;
          }
          return emptyResult();
        }
        if (sql.startsWith("SELECT pg_advisory_xact_lock")) {
          releaseLock = await self.acquireAdvisoryLock(String(values[0]));
          return emptyResult();
        }
        return self.query<R>(text, values);
      },
      release() {
        if (releaseLock) {
          releaseLock();
          releaseLock = null;
        }
      },
    };
    return client as unknown as PoolClient;
  }

  async query<R extends QueryResultRow = QueryResultRow>(
    text: string,
    values: unknown[] = []
  ): Promise<QueryResult<R>> {
    const sql = text.replace(/\s+/g, " ").trim();
    const nowMs = this.now.getTime();
    const isUnexpired = (g: FakeGrant) => g.expires_at === null || g.expires_at.getTime() > nowMs;

    // --- Balance query ---
    if (sql.startsWith("SELECT COALESCE(SUM(CASE WHEN kind = 'sub_cycle'")) {
      const userId = String(values[0]);
      let monthly = 0;
      let permanent = 0;
      for (const g of this.grants) {
        if (g.user_id !== userId || g.remaining <= 0 || !isUnexpired(g)) continue;
        if (g.kind === "sub_cycle") monthly += g.remaining;
        else permanent += g.remaining;
      }
      return rowsResult([{ monthly, permanent }] as unknown as R[]);
    }

    // --- User verification check ---
    if (sql === `SELECT "emailVerified" FROM "user" WHERE id = $1`) {
      const u = this.users.get(String(values[0]));
      return rowsResult((u ? [{ emailVerified: u.emailVerified }] : []) as unknown as R[]);
    }

    // --- User existence / lookup by id or email ---
    if (sql === `SELECT id FROM "user" WHERE id = $1`) {
      const u = this.users.get(String(values[0]));
      return rowsResult((u ? [{ id: u.id }] : []) as unknown as R[]);
    }
    if (sql === `SELECT id FROM "user" WHERE LOWER(email) = LOWER($1) LIMIT 1`) {
      const target = String(values[0]).toLowerCase();
      const u = [...this.users.values()].find((x) => x.email.toLowerCase() === target);
      return rowsResult((u ? [{ id: u.id }] : []) as unknown as R[]);
    }
    if (sql === `SELECT id, email, name, "emailVerified" FROM "user" WHERE id = $1`) {
      const u = this.users.get(String(values[0]));
      return rowsResult((u ? [u] : []) as unknown as R[]);
    }

    // --- Grant trial / pack ---
    if (sql.startsWith("INSERT INTO credit_grants") && sql.includes("ON CONFLICT (source_event_id) DO NOTHING")) {
      const userId = String(values[0]);
      const amount = Number(values[1]);
      const sourceEventId = String(values[2]);
      const kind: FakeGrant["kind"] = sql.includes("'trial'") ? "trial" : "pack";
      if (this.grants.some((g) => g.source_event_id === sourceEventId)) {
        return rowsResult([] as unknown as R[]);
      }
      const g: FakeGrant = {
        id: this.nextGrantId++,
        user_id: userId,
        kind,
        initial_amount: amount,
        remaining: amount,
        source_event_id: sourceEventId,
        expires_at: null,
        created_at: new Date(this.now),
      };
      this.grants.push(g);
      return rowsResult([{ id: String(g.id) }] as unknown as R[]);
    }

    // --- Check source_event_id ---
    if (sql === "SELECT id FROM credit_grants WHERE source_event_id = $1") {
      const found = this.grants.find((g) => g.source_event_id === String(values[0]));
      return rowsResult((found ? [{ id: String(found.id) }] : []) as unknown as R[]);
    }

    // --- Select sub_cycle grants for expire/revoke ---
    if (sql.startsWith("SELECT id, remaining FROM credit_grants WHERE user_id = $1 AND kind = 'sub_cycle'")) {
      const userId = String(values[0]);
      const matched = this.grants
        .filter((g) => g.user_id === userId && g.kind === "sub_cycle" && (g.remaining > 0 || isUnexpired(g)))
        .map((g) => ({ id: String(g.id), remaining: g.remaining }));
      return rowsResult(matched as unknown as R[]);
    }

    // --- Update sub_cycle remaining=0, expires_at=now() ---
    if (sql.startsWith("UPDATE credit_grants SET remaining = 0, expires_at =")) {
      const id = Number(values[0]);
      const g = this.grants.find((x) => x.id === id);
      if (g) {
        g.remaining = 0;
        g.expires_at = new Date(this.now);
      }
      return emptyResult();
    }

    // --- Insert monthly sub_cycle grant ---
    if (sql.startsWith("INSERT INTO credit_grants") && sql.includes("'sub_cycle'")) {
      const userId = String(values[0]);
      const amount = Number(values[1]);
      const sourceEventId = String(values[2]);
      const periodEnd = new Date(String(values[3]));
      const g: FakeGrant = {
        id: this.nextGrantId++,
        user_id: userId,
        kind: "sub_cycle",
        initial_amount: amount,
        remaining: amount,
        source_event_id: sourceEventId,
        expires_at: periodEnd,
        created_at: new Date(this.now),
      };
      this.grants.push(g);
      return rowsResult([{ id: String(g.id) }] as unknown as R[]);
    }

    // --- hasRecentMonthlyGrant ---
    if (sql.startsWith("SELECT id FROM credit_grants WHERE user_id = $1 AND kind = 'sub_cycle' AND created_at >")) {
      const userId = String(values[0]);
      const hours = Number(values[1]);
      const cutoff = nowMs - hours * 3600 * 1000;
      const found = this.grants.find(
        (g) => g.user_id === userId && g.kind === "sub_cycle" && g.created_at.getTime() > cutoff && isUnexpired(g)
      );
      return rowsResult((found ? [{ id: String(found.id) }] : []) as unknown as R[]);
    }

    // --- Select active grants ordered expiry-first ---
    if (sql.startsWith("SELECT id, remaining FROM credit_grants WHERE user_id = $1 AND remaining > 0")) {
      const userId = String(values[0]);
      const active = this.grants
        .filter((g) => g.user_id === userId && g.remaining > 0 && isUnexpired(g))
        .sort((a, b) => {
          const ae = a.expires_at ? a.expires_at.getTime() : Number.POSITIVE_INFINITY;
          const be = b.expires_at ? b.expires_at.getTime() : Number.POSITIVE_INFINITY;
          if (ae !== be) return ae - be;
          return a.id - b.id;
        })
        .map((g) => ({ id: String(g.id), remaining: g.remaining }));
      return rowsResult(active as unknown as R[]);
    }

    // --- Deduct from grant ---
    if (sql === "UPDATE credit_grants SET remaining = remaining - $1 WHERE id = $2") {
      const take = Number(values[0]);
      const id = Number(values[1]);
      const g = this.grants.find((x) => x.id === id);
      if (g) g.remaining -= take;
      return emptyResult();
    }

    // --- Restore grant on refund ---
    if (sql.startsWith("UPDATE credit_grants SET remaining = LEAST(initial_amount, remaining + $1)")) {
      const restore = Number(values[0]);
      const id = Number(values[1]);
      const g = this.grants.find((x) => x.id === id && isUnexpired(x));
      if (!g) return rowsResult([] as unknown as R[]);
      g.remaining = Math.min(g.initial_amount, g.remaining + restore);
      return rowsResult([{ id: String(g.id) }] as unknown as R[]);
    }

    // --- Insert credit_events ---
    if (sql.startsWith("INSERT INTO credit_events")) {
      const hasRunId = sql.includes("run_id");
      const reasonMatch = sql.match(/'([a-z_]+)'\)$/);
      const reason = reasonMatch ? reasonMatch[1] : "unknown";
      const ev: FakeCreditEvent = hasRunId
        ? {
            id: this.nextEventId++,
            user_id: String(values[0]),
            grant_id: values[1] !== null ? Number(values[1]) : null,
            run_id: String(values[2]),
            delta: Number(values[3]),
            reason,
            created_at: new Date(this.now),
          }
        : {
            id: this.nextEventId++,
            user_id: String(values[0]),
            grant_id: values[1] !== null ? Number(values[1]) : null,
            run_id: null,
            delta: Number(values[2]),
            reason,
            created_at: new Date(this.now),
          };
      this.events.push(ev);
      return emptyResult();
    }

    // --- Select credit_events for refund ---
    if (sql.startsWith("SELECT grant_id, delta FROM credit_events WHERE user_id = $1 AND run_id = $2")) {
      const userId = String(values[0]);
      const runId = String(values[1]);
      const rows = this.events
        .filter((e) => e.user_id === userId && e.run_id === runId && e.reason === "run" && e.delta < 0)
        .map((e) => ({ grant_id: e.grant_id !== null ? String(e.grant_id) : null, delta: e.delta }));
      return rowsResult(rows as unknown as R[]);
    }

    // --- credit_runs ---
    if (sql === "SELECT user_id, status FROM credit_runs WHERE run_id = $1 FOR UPDATE") {
      const r = this.runs.get(String(values[0]));
      return rowsResult((r ? [{ user_id: r.user_id, status: r.status }] : []) as unknown as R[]);
    }
    if (sql.startsWith("INSERT INTO credit_runs")) {
      const run: FakeCreditRun = {
        run_id: String(values[0]),
        user_id: String(values[1]),
        kind: String(values[2]),
        credits_cost: Number(values[3]),
        status: "reserved",
        created_at: new Date(this.now),
        updated_at: new Date(this.now),
      };
      this.runs.set(run.run_id, run);
      return emptyResult();
    }
    if (sql.startsWith("UPDATE credit_runs SET status = 'settled'")) {
      const runId = String(values[0]);
      const userId = String(values[1]);
      const r = this.runs.get(runId);
      if (r && r.user_id === userId && r.status === "reserved") {
        r.status = "settled";
        r.updated_at = new Date(this.now);
        return rowsResult([{ run_id: r.run_id }] as unknown as R[]);
      }
      return rowsResult([] as unknown as R[]);
    }
    if (sql.startsWith("UPDATE credit_runs SET status = 'refunded'")) {
      const runId = String(values[0]);
      const userId = String(values[1]);
      const r = this.runs.get(runId);
      if (r && r.user_id === userId && r.status === "reserved") {
        r.status = "refunded";
        r.updated_at = new Date(this.now);
        return rowsResult([{ run_id: r.run_id }] as unknown as R[]);
      }
      return rowsResult([] as unknown as R[]);
    }

    // --- billing_accounts ---
    if (sql.startsWith("SELECT user_id, kelviq_customer_id, plan_id, status, current_period_end FROM billing_accounts WHERE user_id = $1")) {
      const acc = this.billingAccounts.get(String(values[0]));
      return rowsResult((acc ? [acc] : []) as unknown as R[]);
    }
    if (sql === "SELECT user_id FROM billing_accounts WHERE kelviq_customer_id = $1 LIMIT 1") {
      const cid = String(values[0]);
      const acc = [...this.billingAccounts.values()].find((a) => a.kelviq_customer_id === cid);
      return rowsResult((acc ? [{ user_id: acc.user_id }] : []) as unknown as R[]);
    }
    if (sql.startsWith("INSERT INTO billing_accounts")) {
      const userId = String(values[0]);
      const kelviqCustomerId = values[1] ? String(values[1]) : null;
      const planId = String(values[2]);
      const status = String(values[3]);
      const periodEnd = values[4] ? new Date(String(values[4])) : null;
      const existing = this.billingAccounts.get(userId);
      this.billingAccounts.set(userId, {
        user_id: userId,
        kelviq_customer_id: kelviqCustomerId ?? existing?.kelviq_customer_id ?? null,
        plan_id: planId,
        status,
        current_period_end: periodEnd,
        updated_at: new Date(this.now),
      });
      return emptyResult();
    }

    // --- billing_events ---
    if (sql.startsWith("INSERT INTO billing_events")) {
      const eventId = String(values[0]);
      const eventType = String(values[1]);
      if (this.billingEvents.has(eventId)) {
        return rowsResult([] as unknown as R[]);
      }
      this.billingEvents.set(eventId, {
        event_id: eventId,
        event_type: eventType,
        received_at: new Date(this.now),
      });
      return rowsResult([{ event_id: eventId }] as unknown as R[]);
    }

    throw new Error(`FakePgPool unhandled SQL: ${sql}`);
  }
}

function emptyResult<R extends QueryResultRow>(): QueryResult<R> {
  return { rows: [], rowCount: 0, command: "", oid: 0, fields: [] };
}

function rowsResult<R extends QueryResultRow>(rows: R[]): QueryResult<R> {
  return { rows, rowCount: rows.length, command: "", oid: 0, fields: [] };
}
