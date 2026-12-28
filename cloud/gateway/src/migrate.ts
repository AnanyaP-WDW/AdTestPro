import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { getMigrations } from "better-auth/db/migration";

import { createAuth } from "./auth.js";
import { loadConfig } from "./config.js";
import { createPool } from "./db.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/**
 * Startup migration sequence:
 * 1) Run Better Auth built-in migrations so "user", "session", "account", "verification" exist.
 * 2) Run idempotent sql/001_cloud.sql (all FKs reference "user"(id)).
 */
async function main(): Promise<void> {
  const config = loadConfig();
  const pool = createPool(config.databaseUrl);
  try {
    const auth = createAuth(pool, config);
    const { runMigrations } = await getMigrations(auth.options);
    await runMigrations();

    const sqlPath = path.resolve(__dirname, "..", "sql", "001_cloud.sql");
    const ddl = await readFile(sqlPath, "utf8");
    await pool.query(ddl);
    console.log("[adtestpro-cloud] migrations complete");
  } finally {
    await pool.end();
  }
}

main().catch((err) => {
  console.error("[adtestpro-cloud] migration failed:", err);
  process.exit(1);
});
