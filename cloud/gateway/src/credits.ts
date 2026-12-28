import type { PoolClient, QueryResult, QueryResultRow } from "pg";

export interface CreditBalance {
  total: number;
  monthly: number;
  permanent: number;
}

export type ReserveResult =
  | { ok: true; idempotent: boolean; balance: CreditBalance }
  | { ok: false; error: "email_unverified" | "insufficient_credits" | "run_conflict" | "invalid_cost"; balance?: CreditBalance };

export interface RefundResult {
  refunded: boolean;
  restoredCredits: number;
  balance: CreditBalance;
}

export interface MonthlyGrantResult {
  granted: boolean;
  dedupedRecent?: boolean;
  expiredPrevious: number;
  balance: CreditBalance;
}

export interface RevokeResult {
  revokedCredits: number;
  revokedGrants: number;
  balance: CreditBalance;
}

export interface Queryable {
  query<R extends QueryResultRow = QueryResultRow>(text: string, values?: unknown[]): Promise<QueryResult<R>>;
}

export interface LockablePool extends Queryable {
  connect(): Promise<PoolClient>;
}

export async function withUserLock<T>(
  pool: LockablePool,
  userId: string,
  fn: (client: PoolClient) => Promise<T>
): Promise<T> {
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    await client.query("SELECT pg_advisory_xact_lock(hashtext($1))", [userId]);
    const result = await fn(client);
    await client.query("COMMIT");
    return result;
  } catch (err) {
    try {
      await client.query("ROLLBACK");
    } catch {
      // Preserve original error if rollback fails.
    }
    throw err;
  } finally {
    client.release();
  }
}

export async function getBalanceTx(db: Queryable, userId: string): Promise<CreditBalance> {
  const res = await db.query<{ monthly: number; permanent: number }>(
    `SELECT
       COALESCE(SUM(CASE WHEN kind = 'sub_cycle' THEN remaining ELSE 0 END), 0)::int AS monthly,
       COALESCE(SUM(CASE WHEN kind <> 'sub_cycle' THEN remaining ELSE 0 END), 0)::int AS permanent
     FROM credit_grants
     WHERE user_id = $1
       AND remaining > 0
       AND (expires_at IS NULL OR expires_at > now())`,
    [userId]
  );
  const row = res.rows[0] ?? { monthly: 0, permanent: 0 };
  const monthly = Number(row.monthly) || 0;
  const permanent = Number(row.permanent) || 0;
  return { total: monthly + permanent, monthly, permanent };
}

export class CreditLedger {
  constructor(private readonly pool: LockablePool) {}

  async getBalance(userId: string): Promise<CreditBalance> {
    return getBalanceTx(this.pool, userId);
  }

  /**
   * Idempotently grants permanent trial credits once per user.
   */
  async grantTrial(userId: string, amount: number): Promise<{ granted: boolean; balance: CreditBalance }> {
    if (!Number.isInteger(amount) || amount <= 0) {
      throw new Error(`Invalid trial amount: ${amount}`);
    }
    return withUserLock(this.pool, userId, async (client) => {
      const sourceEventId = `trial:${userId}`;
      const ins = await client.query<{ id: string }>(
        `INSERT INTO credit_grants (user_id, kind, initial_amount, remaining, source_event_id, expires_at)
         VALUES ($1, 'trial', $2, $2, $3, NULL)
         ON CONFLICT (source_event_id) DO NOTHING
         RETURNING id`,
        [userId, amount, sourceEventId]
      );
      const granted = ins.rows.length > 0;
      if (granted) {
        await client.query(
          `INSERT INTO credit_events (user_id, grant_id, delta, reason)
           VALUES ($1, $2, $3, 'trial')`,
          [userId, ins.rows[0].id, amount]
        );
      }
      const balance = await getBalanceTx(client, userId);
      return { granted, balance };
    });
  }

  /**
   * Idempotently grants a permanent one-time credit pack.
   */
  async grantPack(
    userId: string,
    amount: number,
    sourceEventId: string
  ): Promise<{ granted: boolean; balance: CreditBalance }> {
    if (!Number.isInteger(amount) || amount <= 0) {
      throw new Error(`Invalid pack amount: ${amount}`);
    }
    return withUserLock(this.pool, userId, async (client) => {
      const ins = await client.query<{ id: string }>(
        `INSERT INTO credit_grants (user_id, kind, initial_amount, remaining, source_event_id, expires_at)
         VALUES ($1, 'pack', $2, $2, $3, NULL)
         ON CONFLICT (source_event_id) DO NOTHING
         RETURNING id`,
        [userId, amount, sourceEventId]
      );
      const granted = ins.rows.length > 0;
      if (granted) {
        await client.query(
          `INSERT INTO credit_events (user_id, grant_id, delta, reason)
           VALUES ($1, $2, $3, 'pack')`,
          [userId, ins.rows[0].id, amount]
        );
      }
      const balance = await getBalanceTx(client, userId);
      return { granted, balance };
    });
  }

  /**
   * Non-rollover monthly cycle grant (atomic inside per-user advisory lock):
   * 1) Checks source_event_id idempotency FIRST (replayed webhooks never wipe balance).
   * 2) Optionally checks dedupeWithinHours INSIDE the lock so simultaneous multi-event
   *    purchase storms (invoice.paid + subscription.created + sync) cannot race.
   * 3) Expires all prior sub_cycle rows and logs negative 'expire' audit rows.
   * 4) Inserts the fresh expiring sub_cycle grant.
   */
  async grantMonthlyCycle(
    userId: string,
    amount: number,
    periodEnd: Date,
    sourceEventId: string,
    opts: { dedupeWithinHours?: number } = {}
  ): Promise<MonthlyGrantResult> {
    if (!Number.isInteger(amount) || amount <= 0) {
      throw new Error(`Invalid monthly cycle amount: ${amount}`);
    }
    return withUserLock(this.pool, userId, async (client) => {
      const existing = await client.query<{ id: string }>(
        `SELECT id FROM credit_grants WHERE source_event_id = $1`,
        [sourceEventId]
      );
      if (existing.rows.length > 0) {
        const balance = await getBalanceTx(client, userId);
        return { granted: false, expiredPrevious: 0, balance };
      }

      if (opts.dedupeWithinHours && opts.dedupeWithinHours > 0) {
        const recent = await client.query<{ id: string }>(
          `SELECT id
           FROM credit_grants
           WHERE user_id = $1
             AND kind = 'sub_cycle'
             AND created_at > now() - ($2::numeric * interval '1 hour')
             AND (expires_at IS NULL OR expires_at > now())
           LIMIT 1`,
          [userId, opts.dedupeWithinHours]
        );
        if (recent.rows.length > 0) {
          const balance = await getBalanceTx(client, userId);
          return { granted: false, dedupedRecent: true, expiredPrevious: 0, balance };
        }
      }

      const prev = await client.query<{ id: string; remaining: number }>(
        `SELECT id, remaining
         FROM credit_grants
         WHERE user_id = $1
           AND kind = 'sub_cycle'
           AND (remaining > 0 OR expires_at IS NULL OR expires_at > now())
         FOR UPDATE`,
        [userId]
      );

      let expiredPrevious = 0;
      for (const row of prev.rows) {
        await client.query(
          `UPDATE credit_grants
           SET remaining = 0, expires_at = LEAST(COALESCE(expires_at, now()), now())
           WHERE id = $1`,
          [row.id]
        );
        const rem = Number(row.remaining) || 0;
        if (rem > 0) {
          expiredPrevious += rem;
          await client.query(
            `INSERT INTO credit_events (user_id, grant_id, delta, reason)
             VALUES ($1, $2, $3, 'expire')`,
            [userId, row.id, -rem]
          );
        }
      }

      const ins = await client.query<{ id: string }>(
        `INSERT INTO credit_grants (user_id, kind, initial_amount, remaining, source_event_id, expires_at)
         VALUES ($1, 'sub_cycle', $2, $2, $3, $4)
         RETURNING id`,
        [userId, amount, sourceEventId, periodEnd.toISOString()]
      );
      await client.query(
        `INSERT INTO credit_events (user_id, grant_id, delta, reason)
         VALUES ($1, $2, $3, 'sub_cycle')`,
        [userId, ins.rows[0].id, amount]
      );

      const balance = await getBalanceTx(client, userId);
      return { granted: true, expiredPrevious, balance };
    });
  }

  /**
   * Cancellation revocation:
   * Zeroes remaining AND sets expires_at = now() on all active/unexpired sub_cycle grants
   * (so a same-day cancel -> re-subscribe will NOT trip hasRecentMonthlyGrant()).
   * Preserves permanent trial/pack/admin grants completely untouched.
   */
  async revokeMonthlyCycles(userId: string): Promise<RevokeResult> {
    return withUserLock(this.pool, userId, async (client) => {
      const active = await client.query<{ id: string; remaining: number }>(
        `SELECT id, remaining
         FROM credit_grants
         WHERE user_id = $1
           AND kind = 'sub_cycle'
           AND (remaining > 0 OR expires_at IS NULL OR expires_at > now())
         FOR UPDATE`,
        [userId]
      );

      let revokedCredits = 0;
      for (const row of active.rows) {
        await client.query(
          `UPDATE credit_grants
           SET remaining = 0, expires_at = now()
           WHERE id = $1`,
          [row.id]
        );
        const rem = Number(row.remaining) || 0;
        if (rem > 0) {
          revokedCredits += rem;
          await client.query(
            `INSERT INTO credit_events (user_id, grant_id, delta, reason)
             VALUES ($1, $2, $3, 'expire')`,
            [userId, row.id, -rem]
          );
        }
      }

      const balance = await getBalanceTx(client, userId);
      return { revokedCredits, revokedGrants: active.rows.length, balance };
    });
  }

  /**
   * True when an unexpired sub_cycle grant was created within the last `withinHours`.
   * Used to dedupe secondary webhook events (e.g. invoice.paid without subscription id)
   * during purchase storms without blocking same-day cancel -> re-subscribe.
   */
  async hasRecentMonthlyGrant(userId: string, withinHours = 24): Promise<boolean> {
    const res = await this.pool.query<{ id: string }>(
      `SELECT id
       FROM credit_grants
       WHERE user_id = $1
         AND kind = 'sub_cycle'
         AND created_at > now() - ($2::numeric * interval '1 hour')
         AND (expires_at IS NULL OR expires_at > now())
       LIMIT 1`,
      [userId, withinHours]
    );
    return res.rows.length > 0;
  }

  /**
   * Expiry-first reservation for a server-side AdTestPro run.
   * Requires emailVerified === true. Deducts expiring monthly grants first,
   * then permanent trial/pack grants.
   */
  async reserveRun(
    userId: string,
    runId: string,
    kind: string,
    cost: number
  ): Promise<ReserveResult> {
    if (!Number.isInteger(cost) || cost <= 0) {
      return { ok: false, error: "invalid_cost" };
    }
    return withUserLock(this.pool, userId, async (client) => {
      const userRes = await client.query<{ emailVerified: boolean }>(
        `SELECT "emailVerified" FROM "user" WHERE id = $1`,
        [userId]
      );
      if (!userRes.rows[0] || !userRes.rows[0].emailVerified) {
        const balance = await getBalanceTx(client, userId);
        return { ok: false, error: "email_unverified", balance };
      }

      const existingRun = await client.query<{ user_id: string; status: string }>(
        `SELECT user_id, status FROM credit_runs WHERE run_id = $1 FOR UPDATE`,
        [runId]
      );
      if (existingRun.rows.length > 0) {
        const row = existingRun.rows[0];
        if (row.user_id !== userId || row.status === "refunded") {
          return { ok: false, error: "run_conflict" };
        }
        const balance = await getBalanceTx(client, userId);
        return { ok: true, idempotent: true, balance };
      }

      const grants = await client.query<{ id: string; remaining: number }>(
        `SELECT id, remaining
         FROM credit_grants
         WHERE user_id = $1
           AND remaining > 0
           AND (expires_at IS NULL OR expires_at > now())
         ORDER BY expires_at ASC NULLS LAST, id ASC
         FOR UPDATE`,
        [userId]
      );

      const available = grants.rows.reduce((sum, g) => sum + (Number(g.remaining) || 0), 0);
      if (available < cost) {
        const balance = await getBalanceTx(client, userId);
        return { ok: false, error: "insufficient_credits", balance };
      }

      let needed = cost;
      for (const grant of grants.rows) {
        if (needed <= 0) break;
        const rem = Number(grant.remaining) || 0;
        const take = Math.min(rem, needed);
        if (take <= 0) continue;

        await client.query(
          `UPDATE credit_grants SET remaining = remaining - $1 WHERE id = $2`,
          [take, grant.id]
        );
        await client.query(
          `INSERT INTO credit_events (user_id, grant_id, run_id, delta, reason)
           VALUES ($1, $2, $3, $4, 'run')`,
          [userId, grant.id, runId, -take]
        );
        needed -= take;
      }

      await client.query(
        `INSERT INTO credit_runs (run_id, user_id, kind, credits_cost, status)
         VALUES ($1, $2, $3, $4, 'reserved')`,
        [runId, userId, kind, cost]
      );

      const balance = await getBalanceTx(client, userId);
      return { ok: true, idempotent: false, balance };
    });
  }

  /**
   * Marks a reserved run as settled once the evaluation report is persisted.
   */
  async settleRun(userId: string, runId: string): Promise<{ settled: boolean }> {
    return withUserLock(this.pool, userId, async (client) => {
      const upd = await client.query<{ run_id: string }>(
        `UPDATE credit_runs
         SET status = 'settled', updated_at = now()
         WHERE run_id = $1 AND user_id = $2 AND status = 'reserved'
         RETURNING run_id`,
        [runId, userId]
      );
      return { settled: upd.rows.length > 0 };
    });
  }

  /**
   * Atomically refunds a reserved run back to its exact source grants (only if unexpired).
   * Strictly idempotent: settled or already-refunded runs are no-ops.
   */
  async refundRun(userId: string, runId: string): Promise<RefundResult> {
    return withUserLock(this.pool, userId, async (client) => {
      const upd = await client.query<{ run_id: string }>(
        `UPDATE credit_runs
         SET status = 'refunded', updated_at = now()
         WHERE run_id = $1 AND user_id = $2 AND status = 'reserved'
         RETURNING run_id`,
        [runId, userId]
      );
      if (upd.rows.length === 0) {
        const balance = await getBalanceTx(client, userId);
        return { refunded: false, restoredCredits: 0, balance };
      }

      const deductions = await client.query<{ grant_id: string | null; delta: number }>(
        `SELECT grant_id, delta
         FROM credit_events
         WHERE user_id = $1 AND run_id = $2 AND reason = 'run' AND delta < 0
         ORDER BY id ASC`,
        [userId, runId]
      );

      let restoredCredits = 0;
      for (const ev of deductions.rows) {
        const restore = Math.abs(Number(ev.delta) || 0);
        if (!ev.grant_id || restore <= 0) continue;

        const restored = await client.query<{ id: string }>(
          `UPDATE credit_grants
           SET remaining = LEAST(initial_amount, remaining + $1)
           WHERE id = $2
             AND (expires_at IS NULL OR expires_at > now())
           RETURNING id`,
          [restore, ev.grant_id]
        );
        if (restored.rows.length > 0) {
          restoredCredits += restore;
          await client.query(
            `INSERT INTO credit_events (user_id, grant_id, run_id, delta, reason)
             VALUES ($1, $2, $3, $4, 'refund')`,
            [userId, ev.grant_id, runId, restore]
          );
        }
      }

      const balance = await getBalanceTx(client, userId);
      return { refunded: true, restoredCredits, balance };
    });
  }

  /**
   * Refunds orphaned reserved runs older than maxAgeMinutes that have no saved
   * evaluation_runs row (protects users against container SIGKILL/OOM mid-run).
   */
  async reapStaleReservedRuns(maxAgeMinutes = 15): Promise<number> {
    const stale = await this.pool.query<{ run_id: string; user_id: string }>(
      `SELECT cr.run_id, cr.user_id
       FROM credit_runs cr
       LEFT JOIN evaluation_runs er ON er.evaluation_id = cr.run_id
       WHERE cr.status = 'reserved'
         AND cr.created_at < now() - ($1::numeric * interval '1 minute')
         AND er.evaluation_id IS NULL
       LIMIT 100`,
      [maxAgeMinutes]
    );
    let refunded = 0;
    for (const row of stale.rows) {
      const res = await this.refundRun(row.user_id, row.run_id);
      if (res.refunded) refunded++;
    }
    return refunded;
  }
}
