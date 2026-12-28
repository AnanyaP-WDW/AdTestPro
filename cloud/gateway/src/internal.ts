import { timingSafeEqual } from "node:crypto";

import { Hono } from "hono";

import type { CreditLedger } from "./credits.js";

function safeSecretMatch(presented: string | undefined, expected: string): boolean {
  if (!presented || !expected) return false;
  const a = Buffer.from(presented, "utf8");
  const b = Buffer.from(expected, "utf8");
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}

/**
 * Internal-only credit control plane (bound to INTERNAL_PORT=3001, never exposed
 * through Coolify/Cloudflare) + constant-time X-Internal-Auth defense-in-depth.
 */
export function createInternalApp(ledger: CreditLedger, internalSecret: string): Hono {
  const app = new Hono();

  app.get("/internal/health", (c) => c.json({ ok: true }));

  app.use("/internal/credits/*", async (c, next) => {
    const presented = c.req.header("x-internal-auth");
    if (!safeSecretMatch(presented, internalSecret)) {
      return c.json({ error: "unauthorized" }, 401);
    }
    await next();
    return;
  });

  app.post("/internal/credits/reserve", async (c) => {
    const body = await c.req.json<{
      userId?: string;
      runId?: string;
      kind?: string;
      cost?: number;
    }>().catch(() => null);

    if (!body?.userId || !body?.runId || !body?.kind || typeof body.cost !== "number") {
      return c.json({ error: "invalid_request" }, 400);
    }
    const res = await ledger.reserveRun(body.userId, body.runId, body.kind, body.cost);
    if (!res.ok) {
      if (res.error === "email_unverified") {
        return c.json({ error: "email_unverified", balance: res.balance }, 403);
      }
      if (res.error === "insufficient_credits") {
        return c.json({ error: "insufficient_credits", balance: res.balance }, 402);
      }
      if (res.error === "run_conflict") {
        return c.json({ error: "run_conflict" }, 409);
      }
      return c.json({ error: res.error }, 400);
    }
    return c.json({ ok: true, idempotent: res.idempotent, balance: res.balance });
  });

  app.post("/internal/credits/settle", async (c) => {
    const body = await c.req.json<{ userId?: string; runId?: string }>().catch(() => null);
    if (!body?.userId || !body?.runId) {
      return c.json({ error: "invalid_request" }, 400);
    }
    const res = await ledger.settleRun(body.userId, body.runId);
    return c.json({ ok: true, settled: res.settled });
  });

  app.post("/internal/credits/refund", async (c) => {
    const body = await c.req.json<{ userId?: string; runId?: string }>().catch(() => null);
    if (!body?.userId || !body?.runId) {
      return c.json({ error: "invalid_request" }, 400);
    }
    const res = await ledger.refundRun(body.userId, body.runId);
    return c.json({
      ok: true,
      refunded: res.refunded,
      restoredCredits: res.restoredCredits,
      balance: res.balance,
    });
  });

  return app;
}
