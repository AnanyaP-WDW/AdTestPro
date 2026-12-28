import { serve } from "@hono/node-server";

import { createPublicApp, type AuthFacade } from "./app.js";
import { createAuth } from "./auth.js";
import { BillingService } from "./billing.js";
import { loadConfig } from "./config.js";
import { CreditLedger } from "./credits.js";
import { createPool } from "./db.js";
import { createInternalApp } from "./internal.js";
import { KelviqClient } from "./kelviq.js";

const config = loadConfig();
const pool = createPool(config.databaseUrl);
const ledger = new CreditLedger(pool);
const kelviq = new KelviqClient(config);
const billing = new BillingService(pool, ledger, kelviq, config);

const betterAuthInstance = createAuth(pool, config, async (userId) => {
  await ledger.grantTrial(userId, config.trialCredits);
});

const authFacade: AuthFacade = {
  handler: (req) => betterAuthInstance.handler(req),
  getSessionUser: async (headers) => {
    const sess = await betterAuthInstance.api.getSession({ headers });
    if (!sess?.user?.id) return null;
    return {
      id: sess.user.id,
      email: sess.user.email,
      name: sess.user.name,
      emailVerified: Boolean(sess.user.emailVerified),
    };
  },
};

const publicApp = createPublicApp({
  config,
  auth: authFacade,
  ledger,
  billing,
});

const internalApp = createInternalApp(ledger, config.internalProxySecret);

const publicServer = serve(
  {
    fetch: publicApp.fetch,
    hostname: config.host,
    port: config.port,
  },
  (info) => {
    console.log(
      `[adtestpro-cloud] public gateway listening on http://${info.address}:${info.port} (kelviq=${config.kelviqEnv})`
    );
  }
);

const internalServer = serve(
  {
    fetch: internalApp.fetch,
    hostname: config.internalHost,
    port: config.internalPort,
  },
  (info) => {
    console.log(
      `[adtestpro-cloud] internal credit server listening on http://${info.address}:${info.port}`
    );
  }
);

function shutdown(signal: string): void {
  console.log(`[adtestpro-cloud] received ${signal}, shutting down`);
  clearInterval(reaperTimer);
  publicServer.close();
  internalServer.close();
  void pool.end().finally(() => process.exit(0));
}

// Reap orphaned reserved runs (e.g., if adtestpro-engine was SIGKILLed mid-run).
const runReaper = () => {
  void ledger
    .reapStaleReservedRuns(15)
    .then((n) => {
      if (n > 0) console.log(`[adtestpro-cloud] reaped ${n} stale reserved credit run(s)`);
    })
    .catch((err) => {
      console.error("[adtestpro-cloud] stale run reaper error:", err);
    });
};
runReaper();
const reaperTimer = setInterval(runReaper, 10 * 60_000);
reaperTimer.unref();

process.on("SIGTERM", () => shutdown("SIGTERM"));
process.on("SIGINT", () => shutdown("SIGINT"));
