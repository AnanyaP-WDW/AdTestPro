import { describe, expect, it, vi } from "vitest";

import { cleanSecret, loadConfig } from "../src/config.js";
import { sendEmail } from "../src/email.js";

describe("config sanitization", () => {
  it("strips surrounding quotes and accidental Bearer prefix", () => {
    expect(cleanSecret('  "kq_live_123"  ')).toBe("kq_live_123");
    expect(cleanSecret("'Bearer kq_live_123'")).toBe("kq_live_123");
    expect(cleanSecret("bearer  re_test_abc ")).toBe("re_test_abc");
    expect(cleanSecret(undefined)).toBe("");
  });

  it("enforces required secrets in production", () => {
    expect(() => loadConfig({ NODE_ENV: "production" })).toThrow(/DATABASE_URL/);
    const cfg = loadConfig({
      NODE_ENV: "production",
      DATABASE_URL: "postgres://user:pass@db:5432/app",
      BETTER_AUTH_URL: "https://app.adtest.pro/",
      BETTER_AUTH_SECRET: "a".repeat(64),
      INTERNAL_PROXY_SECRET: "b".repeat(64),
      RESEND_API_KEY: '"Bearer re_12345"',
      KELVIQ_ENV: '"production"',
      KELVIQ_SERVER_API_KEY: "Bearer kq_prod_key",
      KELVIQ_WEBHOOK_SECRET: "whsec_abc123",
    });
    expect(cfg.appUrl).toBe("https://app.adtest.pro");
    expect(cfg.kelviqEnv).toBe("production");
    expect(cfg.resendApiKey).toBe("re_12345");
    expect(cfg.kelviqServerApiKey).toBe("kq_prod_key");
    expect(cfg.trialCredits).toBe(6);
    expect(cfg.proMonthlyCredits).toBe(100);
  });
});

describe("sendEmail", () => {
  it("writes verification links to stderr in dev when RESEND_API_KEY is empty", async () => {
    const spy = vi.spyOn(process.stderr, "write").mockReturnValue(true);
    try {
      await sendEmail(
        { resendApiKey: "", emailFrom: "AdTestPro <noreply@adtest.pro>", isProduction: false },
        { to: "u@example.com", subject: "Verify", text: "https://app.adtest.pro/verify?t=1" }
      );
      expect(spy).toHaveBeenCalledWith(expect.stringContaining("https://app.adtest.pro/verify?t=1"));
    } finally {
      spy.mockRestore();
    }
  });

  it("calls Resend REST API with Bearer auth when configured", async () => {
    const mockFetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({ id: "em_1" }), { status: 200 }));
    await sendEmail(
      { resendApiKey: "re_live_123", emailFrom: "AdTestPro <noreply@adtest.pro>", isProduction: true },
      { to: "u@example.com", subject: "Verify", text: "Hello" },
      mockFetch as unknown as typeof fetch
    );
    expect(mockFetch).toHaveBeenCalledWith(
      "https://api.resend.com/emails",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({ Authorization: "Bearer re_live_123" }),
      })
    );
  });
});
