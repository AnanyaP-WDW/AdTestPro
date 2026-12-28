/**
 * Gateway configuration with strict env sanitization.
 *
 * Copy-pasting secrets in Coolify/Docker UIs frequently introduces surrounding
 * quotes or accidental "Bearer " prefixes. cleanSecret() normalizes every secret
 * and enum value before it reaches auth, email, or billing clients.
 */

export type KelviqEnv = "sandbox" | "production";

export interface GatewayConfig {
  nodeEnv: string;
  isProduction: boolean;
  port: number;
  internalPort: number;
  host: string;
  internalHost: string;
  databaseUrl: string;
  appUrl: string;
  betterAuthUrl: string;
  betterAuthSecret: string;
  internalProxySecret: string;
  engineUrl: string;
  resendApiKey: string;
  emailFrom: string;
  kelviqEnv: KelviqEnv;
  kelviqServerApiKey: string;
  kelviqWebhookSecret: string;
  kelviqProPlanId: string;
  kelviqCheckoutUrl: string;
  trialCredits: number;
  proMonthlyCredits: number;
}

export function cleanSecret(raw: string | undefined): string {
  if (!raw) return "";
  let s = raw.trim();
  if ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'"))) {
    s = s.slice(1, -1).trim();
  }
  if (/^bearer\s+/i.test(s)) {
    s = s.replace(/^bearer\s+/i, "").trim();
  }
  return s;
}

function parseIntEnv(raw: string | undefined, fallback: number, min = 1): number {
  const cleaned = cleanSecret(raw);
  if (!cleaned) return fallback;
  const n = Number.parseInt(cleaned, 10);
  if (!Number.isFinite(n) || n < min) return fallback;
  return n;
}

function parseKelviqEnv(raw: string | undefined): KelviqEnv {
  const v = cleanSecret(raw).toLowerCase();
  if (v === "production" || v === "prod" || v === "live") return "production";
  return "sandbox";
}

function stripTrailingSlash(url: string): string {
  return url.replace(/\/+$/, "");
}

export function loadConfig(env: NodeJS.ProcessEnv = process.env): GatewayConfig {
  const nodeEnv = cleanSecret(env.NODE_ENV) || "development";
  const isProduction = nodeEnv === "production";

  const betterAuthUrl = stripTrailingSlash(
    cleanSecret(env.BETTER_AUTH_URL) || cleanSecret(env.APP_URL) || "http://localhost:3000"
  );
  const appUrl = stripTrailingSlash(cleanSecret(env.APP_URL) || betterAuthUrl);

  const cfg: GatewayConfig = {
    nodeEnv,
    isProduction,
    port: parseIntEnv(env.PORT, 3000, 1),
    internalPort: parseIntEnv(env.INTERNAL_PORT, 3001, 1),
    host: cleanSecret(env.HOST) || "0.0.0.0",
    internalHost: cleanSecret(env.INTERNAL_HOST) || "0.0.0.0",
    databaseUrl: cleanSecret(env.DATABASE_URL),
    appUrl,
    betterAuthUrl,
    betterAuthSecret: cleanSecret(env.BETTER_AUTH_SECRET),
    internalProxySecret: cleanSecret(env.INTERNAL_PROXY_SECRET),
    engineUrl: stripTrailingSlash(cleanSecret(env.ADTESTPRO_ENGINE_URL) || "http://127.0.0.1:8000"),
    resendApiKey: cleanSecret(env.RESEND_API_KEY),
    emailFrom: cleanSecret(env.EMAIL_FROM) || "AdTestPro <noreply@adtest.pro>",
    kelviqEnv: parseKelviqEnv(env.KELVIQ_ENV),
    kelviqServerApiKey: cleanSecret(env.KELVIQ_SERVER_API_KEY),
    kelviqWebhookSecret: cleanSecret(env.KELVIQ_WEBHOOK_SECRET),
    kelviqProPlanId: cleanSecret(env.KELVIQ_PRO_PLAN_ID) || "pro-monthly",
    kelviqCheckoutUrl: cleanSecret(env.KELVIQ_CHECKOUT_URL),
    trialCredits: parseIntEnv(env.TRIAL_CREDITS, 6, 1),
    proMonthlyCredits: parseIntEnv(env.PRO_MONTHLY_CREDITS, 100, 1),
  };

  if (isProduction) {
    const missing: string[] = [];
    if (!cfg.databaseUrl) missing.push("DATABASE_URL");
    if (!cfg.betterAuthSecret || cfg.betterAuthSecret.length < 32) {
      missing.push("BETTER_AUTH_SECRET (>=32 chars)");
    }
    if (!cfg.internalProxySecret || cfg.internalProxySecret.length < 32) {
      missing.push("INTERNAL_PROXY_SECRET (>=32 chars)");
    }
    if (!cfg.resendApiKey) missing.push("RESEND_API_KEY");
    if (!cfg.kelviqServerApiKey) missing.push("KELVIQ_SERVER_API_KEY");
    if (!cfg.kelviqWebhookSecret) missing.push("KELVIQ_WEBHOOK_SECRET");
    if (missing.length > 0) {
      throw new Error(`Missing required production environment variables: ${missing.join(", ")}`);
    }
    if (cfg.betterAuthSecret === cfg.internalProxySecret) {
      throw new Error("BETTER_AUTH_SECRET and INTERNAL_PROXY_SECRET must be distinct in production");
    }
  } else {
    // Dev-only fallbacks so offline tests and local compose work smoothly.
    if (!cfg.betterAuthSecret) cfg.betterAuthSecret = "dev-only-better-auth-secret-32chars!!";
    if (!cfg.internalProxySecret) cfg.internalProxySecret = "dev-only-internal-proxy-secret-32ch!";
  }

  return cfg;
}
