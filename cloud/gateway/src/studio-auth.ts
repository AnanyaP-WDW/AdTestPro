/**
 * Dedicated Better Auth Studio entrypoint (`--config ./src/studio-auth.ts`).
 * Never imported by the main server or migrator so no duplicate pg.Pool is created.
 */
import { createAuth } from "./auth.js";
import { loadConfig } from "./config.js";
import { CreditLedger } from "./credits.js";
import { createPool } from "./db.js";

const config = loadConfig();
const pool = createPool(config.databaseUrl);
const ledger = new CreditLedger(pool);

export const auth = createAuth(pool, config, async (userId) => {
  await ledger.grantTrial(userId, config.trialCredits);
});

export default auth;
