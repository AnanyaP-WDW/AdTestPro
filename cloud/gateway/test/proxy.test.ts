import { describe, expect, it, vi } from "vitest";

import { createPublicApp, type AuthFacade, type SessionUser } from "../src/app.js";
import { BillingService } from "../src/billing.js";
import { loadConfig } from "../src/config.js";
import { CreditLedger } from "../src/credits.js";
import { KelviqClient } from "../src/kelviq.js";
import {
  CLOUD_USER_HEADER,
  sanitizeNextPath,
  signCloudUserHeader,
  verifyCloudUserHeader,
} from "../src/proxy.js";
import { FakePgPool } from "./fake-db.js";

describe("proxy signing & redirect hygiene", () => {
  it("signs and verifies X-Cloud-User and rejects tampering or expired timestamps", () => {
    const secret = "s".repeat(64);
    const nowSec = 1_766_860_000;
    const header = signCloudUserHeader(
      {
        uid: "u1",
        email: "u@example.com",
        name: "Jane",
        emailVerified: true,
        plan: "pro",
        status: "active",
        creditsMonthly: 90,
        creditsPermanent: 6,
        ts: nowSec,
      },
      secret
    );

    const ok = verifyCloudUserHeader(header, secret, nowSec + 10);
    expect(ok?.uid).toBe("u1");
    expect(ok?.creditsMonthly).toBe(90);

    // Expired (>30s skew)
    expect(verifyCloudUserHeader(header, secret, nowSec + 45)).toBeNull();
    // Wrong secret
    expect(verifyCloudUserHeader(header, "wrong".repeat(16), nowSec)).toBeNull();
    // Tampered payload
    expect(verifyCloudUserHeader("x" + header.slice(1), secret, nowSec)).toBeNull();
  });

  it("prevents open redirects in sanitizeNextPath", () => {
    expect(sanitizeNextPath("/ab")).toBe("/ab");
    expect(sanitizeNextPath("/runs/eval-123?tab=1")).toBe("/runs/eval-123?tab=1");
    expect(sanitizeNextPath("https://evil.com")).toBe("/");
    expect(sanitizeNextPath("//evil.com/phish")).toBe("/");
    expect(sanitizeNextPath("/\\evil.com")).toBe("/");
    expect(sanitizeNextPath("/auth?next=/")).toBe("/");
  });
});

describe("public gateway routes & reverse proxy", () => {
  function setup(sessionUser: SessionUser | null, engineFetch = vi.fn()) {
    const db = new FakePgPool();
    db.addUser({ id: "u1", email: "u@example.com", name: "Jane", emailVerified: true });
    const ledger = new CreditLedger(db);
    const config = loadConfig({
      NODE_ENV: "test",
      APP_URL: "https://app.adtest.pro",
      BETTER_AUTH_URL: "https://app.adtest.pro",
      BETTER_AUTH_SECRET: "a".repeat(64),
      INTERNAL_PROXY_SECRET: "b".repeat(64),
      ADTESTPRO_ENGINE_URL: "http://engine:8000",
      KELVIQ_WEBHOOK_SECRET: "whsec_dGVzdHNlY3JldA==",
    });
    const kelviq = new KelviqClient(config, vi.fn() as unknown as typeof fetch);
    const billing = new BillingService(db, ledger, kelviq, config, () => db.now);
    const auth: AuthFacade = {
      handler: async () => new Response(JSON.stringify({ ok: true }), { status: 200 }),
      getSessionUser: async () => sessionUser,
    };
    const app = createPublicApp({
      config,
      auth,
      ledger,
      billing,
      fetchImpl: engineFetch as unknown as typeof fetch,
    });
    return { app, db, ledger, config, engineFetch };
  }

  it("redirects unauthenticated HTML requests to /auth and returns 401 for /api/*", async () => {
    const { app, engineFetch } = setup(null);

    const htmlRes = await app.request("https://app.adtest.pro/runs");
    expect(htmlRes.status).toBe(302);
    expect(htmlRes.headers.get("location")).toBe("/auth?next=%2Fruns");
    expect(engineFetch).not.toHaveBeenCalled();

    const apiRes = await app.request("https://app.adtest.pro/api/runs/eval-1/probe", {
      method: "POST",
      headers: { origin: "https://app.adtest.pro" },
    });
    expect(apiRes.status).toBe(401);
    expect(engineFetch).not.toHaveBeenCalled();
  });

  it("strips spoofed X-Cloud-User, injects signed header, and preserves 303 redirects", async () => {
    const engineFetch = vi.fn().mockResolvedValue(
      new Response(null, {
        status: 303,
        headers: { location: "/runs/eval-abc/live" },
      })
    );
    const { app, ledger, config } = setup(
      { id: "u1", email: "u@example.com", name: "Jane", emailVerified: true },
      engineFetch
    );
    await ledger.grantTrial("u1", 6);

    const res = await app.request("https://app.adtest.pro/evaluate", {
      method: "POST",
      headers: {
        origin: "https://app.adtest.pro",
        [CLOUD_USER_HEADER]: "spoofed.header",
      },
      body: "brief=hello",
    });

    expect(res.status).toBe(303);
    expect(res.headers.get("location")).toBe("/runs/eval-abc/live");
    expect(res.headers.get("cache-control")).toBe("no-store");

    const [, init] = engineFetch.mock.calls[0];
    expect(init.redirect).toBe("manual");
    const signedHeader = (init.headers as Headers).get(CLOUD_USER_HEADER);
    expect(signedHeader).not.toBe("spoofed.header");
    const parsed = verifyCloudUserHeader(signedHeader ?? undefined, config.internalProxySecret);
    expect(parsed).toMatchObject({ uid: "u1", creditsPermanent: 6, emailVerified: true });
  });

  it("rejects oversized request bodies with 413 before reaching the engine", async () => {
    const engineFetch = vi.fn();
    const { app } = setup(
      { id: "u1", email: "u@example.com", name: "Jane", emailVerified: true },
      engineFetch
    );

    const bigBody = "x".repeat(70 * 1024);
    const res = await app.request("https://app.adtest.pro/api/runs/eval-1/probe", {
      method: "POST",
      headers: { origin: "https://app.adtest.pro", "content-type": "application/json" },
      body: bigBody,
    });
    expect(res.status).toBe(413);
    expect(engineFetch).not.toHaveBeenCalled();
  });

  it("serves /api/me with live balance and rejects cross-origin writes", async () => {
    const { app, ledger } = setup({
      id: "u1",
      email: "u@example.com",
      name: "Jane",
      emailVerified: true,
    });
    await ledger.grantTrial("u1", 6);

    const me = await app.request("https://app.adtest.pro/api/me");
    expect(me.status).toBe(200);
    expect(me.headers.get("cache-control")).toBe("no-store");
    expect(await me.json()).toMatchObject({
      user: { id: "u1", emailVerified: true },
      billing: { planId: "free", isPro: false },
      credits: { total: 6, monthly: 0, permanent: 6 },
    });

    const csrf = await app.request("https://app.adtest.pro/api/billing/checkout", {
      method: "POST",
      headers: { origin: "https://evil.example" },
    });
    expect(csrf.status).toBe(403);

    const hugeWebhook = await app.request("https://app.adtest.pro/api/webhooks/kelviq", {
      method: "POST",
      body: "a".repeat(300 * 1024),
    });
    expect(hugeWebhook.status).toBe(413);
  });

  it("blocks reflected XSS in /auth/reset-password and rejects spoofed X-Forwarded-Host CSRF", async () => {
    const { app } = setup(null);
    const xssRes = await app.request(
      "https://app.adtest.pro/auth/reset-password?token=%3C%2Fscript%3E%3Cscript%3Ealert(1)%3C%2Fscript%3E"
    );
    expect(xssRes.status).toBe(200);
    expect(xssRes.headers.get("referrer-policy")).toBe("no-referrer");
    const html = await xssRes.text();
    expect(html).not.toContain("alert(1)");

    const spoofCsrf = await app.request("https://app.adtest.pro/api/billing/checkout", {
      method: "POST",
      headers: {
        origin: "https://evil.example",
        "x-forwarded-host": "evil.example",
      },
    });
    expect(spoofCsrf.status).toBe(403);
  });
});
