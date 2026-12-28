import type { GatewayConfig } from "./config.js";

export interface OutboundEmail {
  to: string;
  subject: string;
  text: string;
}

/**
 * Minimal transactional email sender via Resend REST API (zero SDK deps).
 * In non-production with empty RESEND_API_KEY, logs the email to stderr so
 * local development and offline tests work without external network access.
 */
export async function sendEmail(
  config: Pick<GatewayConfig, "resendApiKey" | "emailFrom" | "isProduction">,
  msg: OutboundEmail,
  fetchImpl: typeof fetch = fetch
): Promise<void> {
  if (!config.resendApiKey) {
    if (config.isProduction) {
      throw new Error("RESEND_API_KEY is required in production");
    }
    process.stderr.write(
      `[adtestpro-cloud][dev-email] to=${msg.to} subject=${JSON.stringify(msg.subject)}\n${msg.text}\n---\n`
    );
    return;
  }

  const res = await fetchImpl("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${config.resendApiKey}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      from: config.emailFrom,
      to: [msg.to],
      subject: msg.subject,
      text: msg.text,
    }),
  });

  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`Resend API ${res.status}: ${body.slice(0, 300)}`);
  }
}

export function verificationEmailText(url: string, trialCredits: number): string {
  return [
    "Welcome to AdTestPro Cloud!",
    "",
    `Verify your email address to unlock your ${trialCredits} free trial credits:`,
    url,
    "",
    "If you did not create an AdTestPro account, you can safely ignore this email.",
  ].join("\n");
}

export function resetPasswordEmailText(url: string): string {
  return [
    "We received a request to reset your AdTestPro Cloud password.",
    "",
    "Reset your password here:",
    url,
    "",
    "If you did not request a password reset, you can safely ignore this email.",
  ].join("\n");
}
