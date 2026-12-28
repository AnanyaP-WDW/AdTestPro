import { createHmac } from "node:crypto";

import { describe, expect, it, vi } from "vitest";

import { BillingService } from "../src/billing.js";
import { CreditLedger } from "../src/credits.js";
import { KelviqClient, verifyKelviqWebhook } from "../src/kelviq.js";
import { FakePgPool } from "./fake-db.js";

function signBase64(secret: string, id: string, ts: string, body: string): string {
  const key = secret.startsWith("whsec_")
    ? Buffer.from(secret.slice("whsec_".length), "base64")
    : Buffer.from(secret, "utf8");
  const sig = createHmac("sha256", key).update(`${id}.${ts}.${body}`, "utf8").digest("base64");
  return `v1,${sig}`;
}

function signHex(secret: string, id: string, ts: string, body: string): string {
  const sig = createHmac("sha256", Buffer.from(secret, "utf8"))
    .update(`${id}.${ts}.${body}`, "utf8")
    .digest("hex");
  return `v1,${sig}`;
}

describe("verifyKelviqWebhook", () => {
  const rawSecret = "whsec_" + Buffer.from("super-secret-kelviq-signing-key").toString("base64");
  const nowMs = Date.parse("2026-12-28T12:00:00.000Z");
  const ts = String(Math.floor(nowMs / 1000));
  const body = JSON.stringify({ id: "ev_1", type: "invoice.paid" });

  it("accepts Standard Webhooks v1,<base64> and v1,<hex> signatures", () => {
    const b64 = signBase64(rawSecret, "msg_1", ts, body);
    expect(
      verifyKelviqWebhook({
        rawBody: body,
        webhookId: "msg_1",
        webhookTimestamp: ts,
        webhookSignature: b64,
        secret: rawSecret,
        nowMs,
      })
    ).toEqual({ valid: true });

    const hex = signHex("plain_secret_123", "msg_2", ts, body);
    expect(
      verifyKelviqWebhook({
        rawBody: body,
        webhookId: "msg_2",
        webhookTimestamp: ts,
        webhookSignature: hex,
        secret: "plain_secret_123",
        nowMs,
      })
    ).toEqual({ valid: true });
  });

  it("rejects stale timestamps and mismatched signatures with safe diagnostics", () => {
    const oldTs = String(Math.floor(nowMs / 1000) - 600);
    const oldSig = signBase64(rawSecret, "msg_1", oldTs, body);
    expect(
      verifyKelviqWebhook({
        rawBody: body,
        webhookId: "msg_1",
        webhookTimestamp: oldTs,
        webhookSignature: oldSig,
        secret: rawSecret,
        nowMs,
      })
    ).toMatchObject({ valid: false, reason: "timestamp_out_of_tolerance" });

    const bad = verifyKelviqWebhook({
      rawBody: body,
      webhookId: "msg_1",
      webhookTimestamp: ts,
      webhookSignature: "v1,deadbeef",
      secret: rawSecret,
      nowMs,
    });
    expect(bad.valid).toBe(false);
    expect(bad.reason).toBe("signature_mismatch");
    expect(bad.diagnostics?.secretPrefix).toBe("whsec_");
  });
});

describe("KelviqClient", () => {
  const cfg = {
    kelviqEnv: "sandbox" as const,
    kelviqServerApiKey: "kq_test_server_key",
    kelviqProPlanId: "pro-monthly",
    kelviqCheckoutUrl: "",
    appUrl: "https://app.adtest.pro",
  };

  it("appends ?token=<token> to customerPortalUrl and falls back to Kelviq UUID on 404", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response("Not found", { status: 404 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            token: "ptok_abc",
            email: "u@example.com",
            customerPortalUrl: "https://portal.kelviq.com/session",
          }),
          { status: 200 }
        )
      );

    const client = new KelviqClient(cfg, fetchMock as unknown as typeof fetch);
    const url = await client.createPortalSession("user_1", "kq_uuid_1");
    expect(url).toBe("https://portal.kelviq.com/session?token=ptok_abc");
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0][0]).toBe("https://sandboxapi.kelviq.com/api/v1/portal/session/");
  });

  it("parses DRF results[] and returns complete=false on transient 5xx errors", async () => {
    const fetchErr = vi.fn().mockResolvedValue(new Response("502 Bad Gateway", { status: 502 }));
    const c1 = new KelviqClient(cfg, fetchErr as unknown as typeof fetch);
    const res1 = await c1.findLiveSubscription({ userId: "u1", email: "a@example.com" });
    expect(res1.complete).toBe(false);
    expect(res1.sub).toBeNull();

    const fetchOk = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: "sub_99",
              status: "active",
              customer_id: "kq_cust_99",
              cancel_at_period_end: false,
              current_period_start: "2026-12-28T00:00:00Z",
              current_period_end: "2027-01-28T00:00:00Z",
            },
          ],
        }),
        { status: 200 }
      )
    );
    const c2 = new KelviqClient(cfg, fetchOk as unknown as typeof fetch);
    const res2 = await c2.findLiveSubscription({ userId: "u1", email: "a@example.com" });
    expect(res2.complete).toBe(true);
    expect(res2.sub?.id).toBe("sub_99");
  });
});

describe("BillingService", () => {
  const baseCfg = {
    kelviqEnv: "sandbox" as const,
    kelviqServerApiKey: "kq_test_key",
    kelviqProPlanId: "pro-monthly",
    kelviqCheckoutUrl: "",
    appUrl: "https://app.adtest.pro",
    proMonthlyCredits: 100,
  };

  it("does NOT record billing_events when userId cannot be resolved (retries succeed later)", async () => {
    const db = new FakePgPool();
    const ledger = new CreditLedger(db);
    const kelviq = new KelviqClient(baseCfg, vi.fn() as unknown as typeof fetch);
    const billing = new BillingService(db, ledger, kelviq, baseCfg, () => db.now);

    const payload = {
      id: "ev_retry_1",
      type: "invoice.paid",
      data: {
        object: {
          id: "INV-1",
          customer_id: "kq_uuid_1",
          customer: { id: "kq_uuid_1", email: "late@example.com", customer_id: "u_late" },
        },
      },
    };

    const first = await billing.handleWebhookEvent(payload);
    expect(first).toMatchObject({ handled: false, unresolvedUser: true });
    expect(db.billingEvents.has("ev_retry_1")).toBe(false);

    // User exists now -> manual retry from Kelviq Dashboard succeeds!
    db.addUser({ id: "u_late", email: "late@example.com", emailVerified: true });
    const retry = await billing.handleWebhookEvent(payload);
    expect(retry).toMatchObject({ handled: true, action: "granted_monthly_fallback" });
    expect(await ledger.getBalance("u_late")).toEqual({ total: 100, monthly: 100, permanent: 0 });
  });

  it("dedupes multi-event purchase storms and handles cancel + same-day re-subscribe", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "buyer@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);
    await ledger.grantTrial("u1", 6);
    const kelviq = new KelviqClient(baseCfg, vi.fn() as unknown as typeof fetch);
    const billing = new BillingService(db, ledger, kelviq, baseCfg, () => db.now);

    // 1. subscription.created arrives
    await billing.handleWebhookEvent({
      id: "ev_1",
      type: "subscription.created",
      data: {
        object: {
          id: "sub_A",
          status: "active",
          current_period_start: "2026-12-28T10:00:00Z",
          current_period_end: "2027-01-28T10:00:00Z",
          customer: { id: "kq_1", email: "buyer@example.com", customer_id: "u1" },
        },
      },
    });
    expect(await ledger.getBalance("u1")).toEqual({ total: 106, monthly: 100, permanent: 6 });

    // User spends 10 credits immediately
    await ledger.reserveRun("u1", "eval-1", "flash_poll", 10);
    expect(await ledger.getBalance("u1")).toEqual({ total: 96, monthly: 90, permanent: 6 });

    // 2. Secondary invoice.paid (without sub_id) arrives 2 seconds later -> deduped, balance untouched!
    const inv = await billing.handleWebhookEvent({
      id: "ev_2",
      type: "invoice.paid",
      data: {
        object: {
          id: "INV-2",
          customer: { id: "kq_1", email: "buyer@example.com", customer_id: "u1" },
        },
      },
    });
    expect(inv.action).toBe("deduped_recent_monthly");
    expect(await ledger.getBalance("u1")).toEqual({ total: 96, monthly: 90, permanent: 6 });

    // 3. Cancel -> revokes 90 monthly credits, preserves 6 permanent trial credits
    await billing.handleWebhookEvent({
      id: "ev_3",
      type: "subscription.cancelled",
      data: {
        object: {
          id: "sub_A",
          status: "canceled",
          customer: { id: "kq_1", email: "buyer@example.com", customer_id: "u1" },
        },
      },
    });
    expect(await ledger.getBalance("u1")).toEqual({ total: 6, monthly: 0, permanent: 6 });

    // 4. Same-day re-subscribe: invoice.paid arrives FIRST, user spends 2, then subscription.created arrives
    //    -> reverse-order storm must NOT wipe spent credits!
    const resub = await billing.handleWebhookEvent({
      id: "ev_4",
      type: "invoice.paid",
      data: {
        object: {
          id: "INV-4",
          customer: { id: "kq_1", email: "buyer@example.com", customer_id: "u1" },
        },
      },
    });
    expect(resub.action).toBe("granted_monthly_fallback");
    await ledger.reserveRun("u1", "eval-after-resub", "flash_poll", 2);
    const lateSubCreated = await billing.handleWebhookEvent({
      id: "ev_5",
      type: "subscription.created",
      data: {
        object: {
          id: "sub_B",
          status: "active",
          current_period_start: "2026-12-28T11:00:00Z",
          current_period_end: "2027-01-28T11:00:00Z",
          customer: { id: "kq_1", email: "buyer@example.com", customer_id: "u1" },
        },
      },
    });
    expect(lateSubCreated.action).toBe("deduped_recent_monthly");
    expect(await ledger.getBalance("u1")).toEqual({ total: 104, monthly: 98, permanent: 6 });
  });

  it("refuses to revoke active credits when Kelviq pull-sync encounters a transient 5xx error", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "pro@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);
    await ledger.grantTrial("u1", 6);
    const periodEnd = new Date("2027-01-28T00:00:00Z");
    await ledger.grantMonthlyCycle("u1", 100, periodEnd, "sub:sub_1:2026-12-28");
    db.billingAccounts.set("u1", {
      user_id: "u1",
      kelviq_customer_id: "kq_1",
      plan_id: "pro",
      status: "active",
      current_period_end: periodEnd,
      updated_at: db.now,
    });

    const failingFetch = vi.fn().mockResolvedValue(new Response("Upstream error", { status: 503 }));
    const kelviq = new KelviqClient(baseCfg, failingFetch as unknown as typeof fetch);
    const billing = new BillingService(db, ledger, kelviq, baseCfg, () => db.now);

    const sync = await billing.syncAccountFromKelviq({ id: "u1", email: "pro@example.com" }, { force: true });
    expect(sync.complete).toBe(false);
    expect(sync.active).toBe(true);
    expect(await ledger.getBalance("u1")).toEqual({ total: 106, monthly: 100, permanent: 6 });
  });

  it("blocks double-billing by syncing before creating a checkout session", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "pro@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);

    const activeFetch = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          count: 1,
          results: [{ id: "sub_live", status: "active", cancel_at_period_end: false }],
        }),
        { status: 200 }
      )
    );
    const kelviq = new KelviqClient(baseCfg, activeFetch as unknown as typeof fetch);
    const billing = new BillingService(db, ledger, kelviq, baseCfg, () => db.now);

    const checkout = await billing.createCheckoutForUser({ id: "u1", email: "pro@example.com" });
    expect(checkout).toEqual({ alreadyActive: true });
    expect(await ledger.getBalance("u1")).toEqual({ total: 100, monthly: 100, permanent: 0 });
  });

  it("serializes simultaneous multi-event purchase storms atomically inside the user lock", async () => {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "storm@example.com", emailVerified: true });
    const ledger = new CreditLedger(db);
    await ledger.grantTrial("u1", 6);
    const kelviq = new KelviqClient(baseCfg, vi.fn() as unknown as typeof fetch);
    const billing = new BillingService(db, ledger, kelviq, baseCfg, () => db.now);

    const [r1, r2, r3] = await Promise.all([
      billing.handleWebhookEvent({
        id: "ev_storm_1",
        type: "checkout.completed",
        data: { object: { id: "chk_1", customer: { id: "kq_s", email: "storm@example.com", customer_id: "u1" } } },
      }),
      billing.handleWebhookEvent({
        id: "ev_storm_2",
        type: "subscription.created",
        data: { object: { id: "sub_s", status: "active", customer: { id: "kq_s", email: "storm@example.com", customer_id: "u1" } } },
      }),
      billing.handleWebhookEvent({
        id: "ev_storm_3",
        type: "invoice.paid",
        data: { object: { id: "inv_s", customer: { id: "kq_s", email: "storm@example.com", customer_id: "u1" } } },
      }),
    ]);

    const actions = [r1.action, r2.action, r3.action];
    expect(actions.filter((a) => a === "deduped_recent_monthly")).toHaveLength(2);
    expect(await ledger.getBalance("u1")).toEqual({ total: 106, monthly: 100, permanent: 6 });
  });

  it("rejects non-HTTP redirect URLs from Kelviq", async () => {
    const evilFetch = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ url: "javascript:alert(1)" }), { status: 200 })
    );
    const kelviq = new KelviqClient(baseCfg, evilFetch as unknown as typeof fetch);
    await expect(kelviq.createCheckout({ id: "u1", email: "a@example.com" })).rejects.toThrow(/Unsafe checkout URL/);
  });
});
