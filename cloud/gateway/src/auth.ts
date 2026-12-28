import { betterAuth } from "better-auth";
import type { Pool } from "pg";

import type { GatewayConfig } from "./config.js";
import { resetPasswordEmailText, sendEmail, verificationEmailText } from "./email.js";

export type OnEmailVerified = (userId: string) => Promise<void>;

/**
 * Pure Better Auth factory — zero side effects on import.
 * Main server, migrator, and Better Auth Studio share this exact config
 * without opening duplicate pg.Pools.
 */
export function createAuth(
  pool: Pool,
  config: GatewayConfig,
  onEmailVerified?: OnEmailVerified
) {
  const triggerTrial = async (user: { id?: string; emailVerified?: boolean } | null | undefined) => {
    if (!onEmailVerified || !user?.id || !user.emailVerified) return;
    try {
      await onEmailVerified(user.id);
    } catch (err) {
      console.error("[adtestpro-cloud] failed to grant trial credits:", err);
    }
  };

  return betterAuth({
    appName: "AdTestPro Cloud",
    database: pool,
    baseURL: config.betterAuthUrl,
    secret: config.betterAuthSecret,
    trustedOrigins: [config.appUrl, config.betterAuthUrl],
    emailAndPassword: {
      enabled: true,
      // Low-friction signup: enter immediately, verify email to unlock trial credits & runs.
      requireEmailVerification: false,
      minPasswordLength: 8,
      maxPasswordLength: 128,
      sendResetPassword: async ({ user, url }) => {
        await sendEmail(config, {
          to: user.email,
          subject: "Reset your AdTestPro Cloud password",
          text: resetPasswordEmailText(url),
        });
      },
    },
    emailVerification: {
      sendOnSignUp: true,
      autoSignInAfterVerification: true,
      sendVerificationEmail: async ({ user, url }) => {
        await sendEmail(config, {
          to: user.email,
          subject: "Verify your email for AdTestPro Cloud",
          text: verificationEmailText(url, config.trialCredits),
        });
      },
    },
    databaseHooks: {
      user: {
        create: {
          after: async (user) => {
            await triggerTrial(user);
          },
        },
        update: {
          after: async (user) => {
            await triggerTrial(user);
          },
        },
      },
    },
    advanced: {
      useSecureCookies: config.isProduction || config.appUrl.startsWith("https://"),
      defaultCookieAttributes: {
        httpOnly: true,
        sameSite: "lax",
        path: "/",
      },
    },
  });
}

export type AuthInstance = ReturnType<typeof createAuth>;
