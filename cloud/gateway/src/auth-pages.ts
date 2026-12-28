import { sanitizeNextPath } from "./proxy.js";

function safeInlineJson(value: unknown): string {
  return JSON.stringify(value)
    .replaceAll("<", "\\u003c")
    .replaceAll(">", "\\u003e")
    .replaceAll("&", "\\u0026")
    .replaceAll("\u2028", "\\u2028")
    .replaceAll("\u2029", "\\u2029");
}

function escapeHtml(raw: string): string {
  return raw
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function authShell(title: string, bodyHtml: string, scriptJs: string): string {
  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${escapeHtml(title)}</title>
  <link rel="icon" type="image/svg+xml" href="/static/logo.svg">
  <script>
    try {
      var saved = localStorage.getItem('adtestpro-theme');
      if (saved === 'dark' || (!saved && matchMedia('(prefers-color-scheme: dark)').matches)) {
        document.documentElement.classList.add('dark');
      }
    } catch (e) {}
  </script>
  <link rel="stylesheet" href="/static/app.css">
  <style>
    .auth-wrap { max-width: 440px; margin: 56px auto; padding: 0 20px; }
    .auth-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 20px; text-decoration: none; color: var(--ink); }
    .auth-tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-bottom: 18px; background: var(--surface-2); padding: 4px; border-radius: var(--radius-sm); }
    .auth-tab { border: 0; background: transparent; color: var(--ink-2); padding: 8px 12px; border-radius: var(--radius-sm); font-weight: 600; cursor: pointer; min-height: 36px; }
    .auth-tab[aria-selected="true"] { background: var(--surface); color: var(--ink); box-shadow: var(--shadow); }
    .auth-card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 24px; box-shadow: var(--shadow); }
    .auth-field { margin-bottom: 14px; }
    .auth-msg { padding: 10px 12px; border-radius: var(--radius-sm); font-size: 13px; margin-bottom: 14px; border: 1px solid var(--border); }
    .auth-msg--err { background: var(--danger-bg); color: var(--danger-ink); border-color: var(--danger-border); }
    .auth-msg--ok { background: var(--ok-bg); color: var(--ok-ink); border-color: var(--ok-border); }
    .auth-actions { display: flex; flex-direction: column; gap: 10px; margin-top: 16px; }
    .auth-foot { margin-top: 16px; text-align: center; font-size: 12px; color: var(--ink-3); }
    .auth-link-btn { background: none; border: 0; padding: 0; color: var(--accent); cursor: pointer; font-size: 13px; text-decoration: underline; }
  </style>
</head>
<body>
  <main class="auth-wrap">
    <a class="auth-brand" href="/auth">
      <img src="/static/logo.svg" width="28" height="28" alt="" aria-hidden="true">
      <span class="brand__name">AdTestPro Cloud</span>
      <span class="brand__tag">Creative screening</span>
    </a>
    ${bodyHtml}
    <p class="auth-foot">
      Open-source core · <a class="link" href="https://adtest.pro" target="_blank" rel="noopener noreferrer">adtest.pro</a>
    </p>
  </main>
  <script>${scriptJs}</script>
</body>
</html>`;
}

export function renderAuthPage(opts: { next?: string; trialCredits: number; initialMode?: string }): string {
  const safeNext = sanitizeNextPath(opts.next);
  const startSignUp = opts.initialMode === "signup";

  const body = `
    <div class="auth-card">
      <div class="auth-tabs" role="tablist" aria-label="Account access">
        <button type="button" class="auth-tab" id="tab-signin" role="tab" aria-selected="${startSignUp ? "false" : "true"}">Sign in</button>
        <button type="button" class="auth-tab" id="tab-signup" role="tab" aria-selected="${startSignUp ? "true" : "false"}">Create account</button>
      </div>

      <div id="auth-msg" class="auth-msg" role="alert" hidden></div>

      <form id="signin-form" ${startSignUp ? "hidden" : ""}>
        <div class="auth-field">
          <label class="field__label" for="si-email">Email</label>
          <input class="input" id="si-email" name="email" type="email" autocomplete="email" required>
        </div>
        <div class="auth-field">
          <label class="field__label" for="si-password">Password</label>
          <input class="input" id="si-password" name="password" type="password" autocomplete="current-password" required minlength="8">
        </div>
        <div class="auth-actions">
          <button type="submit" class="btn btn--primary" id="si-submit">Sign in</button>
          <button type="button" class="auth-link-btn" id="show-forgot">Forgot password?</button>
        </div>
      </form>

      <form id="signup-form" ${startSignUp ? "" : "hidden"}>
        <div class="auth-field">
          <label class="field__label" for="su-name">Name</label>
          <input class="input" id="su-name" name="name" type="text" autocomplete="name" required maxlength="80">
        </div>
        <div class="auth-field">
          <label class="field__label" for="su-email">Work email</label>
          <input class="input" id="su-email" name="email" type="email" autocomplete="email" required>
        </div>
        <div class="auth-field">
          <label class="field__label" for="su-password">Password (min 8 characters)</label>
          <input class="input" id="su-password" name="password" type="password" autocomplete="new-password" required minlength="8" maxlength="128">
        </div>
        <p class="small muted">Verify your email after signup to unlock <strong>${opts.trialCredits} free trial credits</strong>.</p>
        <div class="auth-actions">
          <button type="submit" class="btn btn--primary" id="su-submit">Create account</button>
        </div>
      </form>

      <form id="forgot-form" hidden>
        <div class="auth-field">
          <label class="field__label" for="fp-email">Account email</label>
          <input class="input" id="fp-email" name="email" type="email" autocomplete="email" required>
        </div>
        <div class="auth-actions">
          <button type="submit" class="btn btn--primary" id="fp-submit">Send reset link</button>
          <button type="button" class="auth-link-btn" id="back-signin">Back to sign in</button>
        </div>
      </form>
    </div>
  `;

  const script = `
  (function () {
    var NEXT = ${safeInlineJson(safeNext)};
    var tabIn = document.getElementById("tab-signin");
    var tabUp = document.getElementById("tab-signup");
    var fIn = document.getElementById("signin-form");
    var fUp = document.getElementById("signup-form");
    var fFp = document.getElementById("forgot-form");
    var msg = document.getElementById("auth-msg");

    function showMsg(text, kind) {
      msg.textContent = text;
      msg.className = "auth-msg " + (kind === "ok" ? "auth-msg--ok" : "auth-msg--err");
      msg.hidden = !text;
    }

    function switchMode(mode) {
      showMsg("", "");
      tabIn.setAttribute("aria-selected", mode === "signin" ? "true" : "false");
      tabUp.setAttribute("aria-selected", mode === "signup" ? "true" : "false");
      fIn.hidden = mode !== "signin";
      fUp.hidden = mode !== "signup";
      fFp.hidden = mode !== "forgot";
    }

    tabIn.addEventListener("click", function () { switchMode("signin"); });
    tabUp.addEventListener("click", function () { switchMode("signup"); });
    document.getElementById("show-forgot").addEventListener("click", function () { switchMode("forgot"); });
    document.getElementById("back-signin").addEventListener("click", function () { switchMode("signin"); });

    async function postJson(url, payload, btn) {
      btn.disabled = true;
      showMsg("", "");
      try {
        var r = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "same-origin",
          body: JSON.stringify(payload)
        });
        var data = await r.json().catch(function () { return {}; });
        if (!r.ok) {
          throw new Error(data.message || data.error || ("Request failed (" + r.status + ")"));
        }
        return data;
      } finally {
        btn.disabled = false;
      }
    }

    fIn.addEventListener("submit", async function (e) {
      e.preventDefault();
      try {
        await postJson("/api/auth/sign-in/email", {
          email: document.getElementById("si-email").value.trim(),
          password: document.getElementById("si-password").value
        }, document.getElementById("si-submit"));
        window.location.replace(NEXT);
      } catch (err) {
        showMsg(err.message || "Sign in failed.", "err");
      }
    });

    fUp.addEventListener("submit", async function (e) {
      e.preventDefault();
      try {
        await postJson("/api/auth/sign-up/email", {
          name: document.getElementById("su-name").value.trim(),
          email: document.getElementById("su-email").value.trim(),
          password: document.getElementById("su-password").value,
          callbackURL: window.location.origin + "/"
        }, document.getElementById("su-submit"));
        window.location.replace(NEXT);
      } catch (err) {
        showMsg(err.message || "Could not create account.", "err");
      }
    });

    fFp.addEventListener("submit", async function (e) {
      e.preventDefault();
      try {
        await postJson("/api/auth/request-password-reset", {
          email: document.getElementById("fp-email").value.trim(),
          redirectTo: window.location.origin + "/auth/reset-password"
        }, document.getElementById("fp-submit"));
        showMsg("If an account exists for that email, a reset link has been sent.", "ok");
      } catch (err) {
        showMsg(err.message || "Could not send reset email.", "err");
      }
    });
  })();
  `;

  return authShell("AdTestPro Cloud — Sign in", body, script);
}

export function renderResetPasswordPage(): string {
  const body = `
    <div class="auth-card">
      <h1 style="font-size:18px;margin-bottom:12px;">Set a new password</h1>
      <div id="auth-msg" class="auth-msg" role="alert" hidden></div>
      <form id="reset-form">
        <div class="auth-field">
          <label class="field__label" for="rp-password">New password (min 8 characters)</label>
          <input class="input" id="rp-password" name="password" type="password" autocomplete="new-password" required minlength="8" maxlength="128">
        </div>
        <div class="auth-actions">
          <button type="submit" class="btn btn--primary" id="rp-submit">Update password</button>
          <a class="link small" href="/auth" style="text-align:center;">Back to sign in</a>
        </div>
      </form>
    </div>
  `;

  // Read token strictly client-side from query string so untrusted input is never interpolated into HTML/script.
  const script = `
  (function () {
    var TOKEN = (new URLSearchParams(window.location.search).get("token") || "").trim();
    var form = document.getElementById("reset-form");
    var msg = document.getElementById("auth-msg");
    function showMsg(text, kind) {
      msg.textContent = text;
      msg.className = "auth-msg " + (kind === "ok" ? "auth-msg--ok" : "auth-msg--err");
      msg.hidden = !text;
    }
    if (!TOKEN || TOKEN.length > 512) {
      showMsg("Reset token is missing or invalid. Request a new password reset link.", "err");
      document.getElementById("rp-submit").disabled = true;
    }
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      var btn = document.getElementById("rp-submit");
      btn.disabled = true;
      try {
        var r = await fetch("/api/auth/reset-password", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ newPassword: document.getElementById("rp-password").value, token: TOKEN })
        });
        var data = await r.json().catch(function () { return {}; });
        if (!r.ok) throw new Error(data.message || data.error || "Password reset failed.");
        showMsg("Password updated! Redirecting to sign in…", "ok");
        setTimeout(function () { window.location.replace("/auth"); }, 1200);
      } catch (err) {
        showMsg(err.message || "Password reset failed.", "err");
      } finally {
        btn.disabled = false;
      }
    });
  })();
  `;

  return authShell("AdTestPro Cloud — Reset password", body, script);
}
