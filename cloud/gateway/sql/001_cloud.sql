-- AdTestPro Cloud schema (idempotent).
-- Runs AFTER Better Auth creates its "user", "session", "account", "verification" tables.

-- 1. Expiry-first credit bucket ledger
CREATE TABLE IF NOT EXISTS credit_grants (
  id              BIGSERIAL PRIMARY KEY,
  user_id         TEXT NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
  kind            TEXT NOT NULL CHECK (kind IN ('trial', 'sub_cycle', 'pack', 'admin')),
  initial_amount  INTEGER NOT NULL CHECK (initial_amount > 0),
  remaining       INTEGER NOT NULL CHECK (remaining >= 0),
  source_event_id TEXT UNIQUE,
  expires_at      TIMESTAMPTZ, -- NULL = permanent (trial/pack), non-NULL = expiring monthly sub_cycle
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_credit_grants_active
  ON credit_grants (user_id, expires_at ASC NULLS LAST, id ASC)
  WHERE remaining > 0;

CREATE TABLE IF NOT EXISTS credit_events (
  id          BIGSERIAL PRIMARY KEY,
  user_id     TEXT NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
  grant_id    BIGINT REFERENCES credit_grants(id) ON DELETE SET NULL,
  run_id      TEXT,
  delta       INTEGER NOT NULL,
  reason      TEXT NOT NULL CHECK (reason IN ('trial', 'sub_cycle', 'pack', 'admin', 'run', 'refund', 'expire')),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_credit_events_run
  ON credit_events (user_id, run_id)
  WHERE run_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS credit_runs (
  run_id       TEXT PRIMARY KEY,
  user_id      TEXT NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
  kind         TEXT NOT NULL,
  credits_cost INTEGER NOT NULL CHECK (credits_cost > 0),
  status       TEXT NOT NULL DEFAULT 'reserved' CHECK (status IN ('reserved', 'settled', 'refunded')),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_credit_runs_user_status
  ON credit_runs (user_id, status);

-- 2. Billing state & webhook idempotency (Kelviq MoR)
CREATE TABLE IF NOT EXISTS billing_accounts (
  user_id             TEXT PRIMARY KEY REFERENCES "user"(id) ON DELETE CASCADE,
  kelviq_customer_id  TEXT UNIQUE,
  plan_id             TEXT NOT NULL DEFAULT 'free',
  status              TEXT NOT NULL DEFAULT 'none',
  current_period_end  TIMESTAMPTZ,
  updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS billing_events (
  event_id     TEXT PRIMARY KEY,
  event_type   TEXT NOT NULL,
  received_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Multi-tenant AdTestPro evaluation runs & user preferences
CREATE TABLE IF NOT EXISTS evaluation_runs (
  evaluation_id     TEXT PRIMARY KEY,
  user_id           TEXT NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  status            TEXT NOT NULL,
  run_type          TEXT NOT NULL DEFAULT 'flash_poll',
  panel_size        INTEGER NOT NULL,
  question_ids      JSONB NOT NULL,
  overall_mean      DOUBLE PRECISION,
  valid_responses   INTEGER NOT NULL,
  missing_responses INTEGER NOT NULL,
  model             TEXT NOT NULL,
  thumb_uri         TEXT,
  thumb_uri_b       TEXT,
  summary           TEXT,
  result_json       JSONB NOT NULL,
  probe_turns_used  INTEGER NOT NULL DEFAULT 0 CHECK (probe_turns_used >= 0)
);

CREATE INDEX IF NOT EXISTS idx_eval_runs_user_created
  ON evaluation_runs (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS user_preferences (
  user_id    TEXT PRIMARY KEY REFERENCES "user"(id) ON DELETE CASCADE,
  prefs_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
