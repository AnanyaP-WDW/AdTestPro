import { describe, expect, it } from "vitest";

import { CreditLedger } from "../src/credits.js";
import { createInternalApp } from "../src/internal.js";
import { FakePgPool } from "./fake-db.js";

describe("CreditLedger", () => {
  it("grants trial credits idempotently and refuses unverified users on spend", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "a@example.com", emailVerified: false });
    const ledger = new CreditLedger(db);

    const blocked = await ledger.reserveRun("u1", "eval-1", "flash_poll", 1);
    expect(blocked).toMatchObject({ ok: false, error: "email_unverified" });

    db.users.get("u1")!.emailVerified = true;
    const g1 = await ledger.grantTrial("u1", 6);
    expect(g1).toEqual({ granted: true, balance: { total: 6, monthly: 0, permanent: 6 } });

    const g2 = await ledger.grantTrial("u1", 6);
    expect(g2).toEqual({ granted: false, balance: { total: 6, monthly: 0, permanent: 6 } });
  });

  it("spends expiring monthly credits BEFORE permanent trial/pack credits", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "a@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);

    await ledger.grantTrial("u1", 6);
    const periodEnd = new Date(db.now.getTime() + 30 * 86400 * 1000);
    await ledger.grantMonthlyCycle("u1", 100, periodEnd, "sub:s1:2026-12-28");

    expect(await ledger.getBalance("u1")).toEqual({ total: 106, monthly: 100, permanent: 6 });

    // Spend 3 credits -> must deduct from monthly (100 -> 97), leaving permanent 6 untouched.
    const r1 = await ledger.reserveRun("u1", "ab-1", "ab_test", 3);
    expect(r1).toEqual({
      ok: true,
      idempotent: false,
      balance: { total: 103, monthly: 97, permanent: 6 },
    });

    // Idempotent duplicate reserve with same runId does NOT double-charge.
    const r1Dup = await ledger.reserveRun("u1", "ab-1", "ab_test", 3);
    expect(r1Dup).toEqual({
      ok: true,
      idempotent: true,
      balance: { total: 103, monthly: 97, permanent: 6 },
    });

    // Spend remaining 97 monthly + 2 permanent = 99
    const r2 = await ledger.reserveRun("u1", "ab-2", "ab_test", 99);
    expect(r2).toEqual({
      ok: true,
      idempotent: false,
      balance: { total: 4, monthly: 0, permanent: 4 },
    });
  });

  it("handles non-rollover monthly renewal idempotently without wiping spent balance on replay", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "a@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);

    await ledger.grantTrial("u1", 6);
    const end1 = new Date(db.now.getTime() + 30 * 86400 * 1000);
    await ledger.grantMonthlyCycle("u1", 100, end1, "sub:s1:2026-12-28");
    await ledger.reserveRun("u1", "eval-1", "flash_poll", 10);
    expect(await ledger.getBalance("u1")).toEqual({ total: 96, monthly: 90, permanent: 6 });

    // Replayed webhook with same source_event_id must be a complete no-op.
    const replay = await ledger.grantMonthlyCycle("u1", 100, end1, "sub:s1:2026-12-28");
    expect(replay).toEqual({
      granted: false,
      expiredPrevious: 0,
      balance: { total: 96, monthly: 90, permanent: 6 },
    });

    // Next billing cycle expires leftover 90 monthly credits (non-rollover) and grants fresh 100.
    const end2 = new Date(db.now.getTime() + 60 * 86400 * 1000);
    const renew = await ledger.grantMonthlyCycle("u1", 100, end2, "sub:s1:2027-01-28");
    expect(renew).toEqual({
      granted: true,
      expiredPrevious: 90,
      balance: { total: 106, monthly: 100, permanent: 6 },
    });
  });

  it("revokes only sub_cycle credits on cancel, preserves permanent credits, and supports same-day re-subscribe", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "a@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);

    await ledger.grantTrial("u1", 6);
    await ledger.grantPack("u1", 20, "pack:ord-1");
    const periodEnd = new Date(db.now.getTime() + 30 * 86400 * 1000);
    await ledger.grantMonthlyCycle("u1", 100, periodEnd, "sub:s1:2026-12-28");

    expect(await ledger.hasRecentMonthlyGrant("u1", 24)).toBe(true);

    // Cancel subscription: 100 monthly revoked, 26 permanent (6 trial + 20 pack) preserved.
    const revoked = await ledger.revokeMonthlyCycles("u1");
    expect(revoked).toEqual({
      revokedCredits: 100,
      revokedGrants: 1,
      balance: { total: 26, monthly: 0, permanent: 26 },
    });

    // CRITICAL Lesson #14: revoked grant MUST have expires_at = now() so same-day
    // re-subscribe does NOT falsely trip hasRecentMonthlyGrant().
    expect(await ledger.hasRecentMonthlyGrant("u1", 24)).toBe(false);

    // Re-subscribe same day with new sub id -> fresh 100 monthly credits granted cleanly.
    const resub = await ledger.grantMonthlyCycle("u1", 100, periodEnd, "sub:s2:2026-12-28");
    expect(resub).toEqual({
      granted: true,
      expiredPrevious: 0,
      balance: { total: 126, monthly: 100, permanent: 26 },
    });
  });

  it("refunds reserved runs atomically back to source grants and never refunds settled runs", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "a@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);

    await ledger.grantTrial("u1", 6);
    const periodEnd = new Date(db.now.getTime() + 30 * 86400 * 1000);
    await ledger.grantMonthlyCycle("u1", 2, periodEnd, "sub:s1:2026-12-28");

    // Reserve 5 credits: takes 2 monthly + 3 permanent.
    const res = await ledger.reserveRun("u1", "ab-fail", "ab_test", 5);
    expect(res).toMatchObject({ ok: true, balance: { total: 3, monthly: 0, permanent: 3 } });

    // Refund restores exact 2 monthly + 3 permanent.
    const ref1 = await ledger.refundRun("u1", "ab-fail");
    expect(ref1).toEqual({
      refunded: true,
      restoredCredits: 5,
      balance: { total: 8, monthly: 2, permanent: 6 },
    });

    // Second refund is an idempotent no-op.
    const ref2 = await ledger.refundRun("u1", "ab-fail");
    expect(ref2).toEqual({
      refunded: false,
      restoredCredits: 0,
      balance: { total: 8, monthly: 2, permanent: 6 },
    });

    // Re-reserving an already-refunded runId must be rejected (cannot execute for free).
    const replayRefunded = await ledger.reserveRun("u1", "ab-fail", "ab_test", 5);
    expect(replayRefunded).toEqual({ ok: false, error: "run_conflict" });

    // Settled runs cannot be refunded.
    await ledger.reserveRun("u1", "eval-ok", "flash_poll", 1);
    expect(await ledger.settleRun("u1", "eval-ok")).toEqual({ settled: true });
    const refSettled = await ledger.refundRun("u1", "eval-ok");
    expect(refSettled.refunded).toBe(false);
    expect(refSettled.balance).toEqual({ total: 7, monthly: 1, permanent: 6 });
  });

  it("serializes concurrent spend attempts via advisory lock without overspending", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "a@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);
    await ledger.grantTrial("u1", 3);

    const results = await Promise.all([
      ledger.reserveRun("u1", "run-a", "ab_test", 2),
      ledger.reserveRun("u1", "run-b", "ab_test", 2),
      ledger.reserveRun("u1", "run-c", "ab_test", 2),
    ]);

    const okCount = results.filter((r) => r.ok).length;
    const failCount = results.filter((r) => !r.ok && r.error === "insufficient_credits").length;
    expect(okCount).toBe(1);
    expect(failCount).toBe(2);
    expect(await ledger.getBalance("u1")).toEqual({ total: 1, monthly: 0, permanent: 1 });
  });
});

describe("Internal credit endpoints", () => {
  it("enforces X-Internal-Auth and exposes reserve/settle/refund", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "a@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);
    await ledger.grantTrial("u1", 6);

    const app = createInternalApp(ledger, "super-secret-token");

    const unauth = await app.request("/internal/credits/reserve", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ userId: "u1", runId: "eval-1", kind: "flash_poll", cost: 1 }),
    });
    expect(unauth.status).toBe(401);

    const ok = await app.request("/internal/credits/reserve", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-internal-auth": "super-secret-token",
      },
      body: JSON.stringify({ userId: "u1", runId: "eval-1", kind: "flash_poll", cost: 1 }),
    });
    expect(ok.status).toBe(200);
    expect(await ok.json()).toMatchObject({ ok: true, balance: { total: 5 } });

    const ref = await app.request("/internal/credits/refund", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-internal-auth": "super-secret-token",
      },
      body: JSON.stringify({ userId: "u1", runId: "eval-1" }),
    });
    expect(ref.status).toBe(200);
    expect(await ref.json()).toMatchObject({ ok: true, refunded: true, balance: { total: 6 } });
  });
});
