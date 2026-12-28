/* AdTestPro Cloud client UX: billing sync, checkout/portal actions, verify banner,
   and proactive credit cost & shortage hints. Loaded ONLY when ADTESTPRO_CLOUD_MODE=1. */
(function () {
  "use strict";

  var body = document.body;
  if (!body || body.getAttribute("data-cloud-mode") !== "1") return;

  var PORTAL_RETURN_KEY = "adtestpro.portalReturn";
  var BG_SYNC_KEY = "adtestpro.bgSynced";
  var billingBusy = false;

  var state = {
    email: body.getAttribute("data-cloud-email") || "",
    verified: body.getAttribute("data-cloud-verified") === "1",
    isPro: body.getAttribute("data-cloud-pro") === "1",
    credits: parseInt(body.getAttribute("data-cloud-credits") || "0", 10) || 0,
    monthly: parseInt(body.getAttribute("data-cloud-credits-monthly") || "0", 10) || 0,
    permanent: parseInt(body.getAttribute("data-cloud-credits-permanent") || "0", 10) || 0,
    maxPersonas: parseInt(body.getAttribute("data-cloud-max-personas") || "12", 10) || 12
  };

  /* -------------------------------------------------------------- toasts */
  function showToast(message, kind) {
    var existing = document.getElementById("cloud-toast");
    if (existing) existing.remove();
    var el = document.createElement("div");
    el.id = "cloud-toast";
    el.className = "cloud-toast" + (kind === "ok" ? " cloud-toast--ok" : kind === "err" ? " cloud-toast--err" : "");
    el.setAttribute("role", "status");
    var span = document.createElement("span");
    span.textContent = message;
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cloud-toast__close";
    btn.setAttribute("aria-label", "Dismiss notification");
    btn.textContent = "×";
    btn.addEventListener("click", function () { el.remove(); });
    el.appendChild(span);
    el.appendChild(btn);
    document.body.appendChild(el);
    window.setTimeout(function () { if (el.parentNode) el.remove(); }, 6000);
  }

  /* --------------------------------------------------- state & DOM sync */
  function updateHeader(me) {
    if (!me) return;
    if (me.user) state.verified = !!me.user.emailVerified;
    if (me.billing) state.isPro = !!me.billing.isPro;
    if (me.credits) {
      state.credits = Number(me.credits.total) || 0;
      state.monthly = Number(me.credits.monthly) || 0;
      state.permanent = Number(me.credits.permanent) || 0;
    }
    var countEl = document.getElementById("cloud-credits-count");
    var pillEl = document.getElementById("cloud-credits-pill");
    if (countEl) countEl.textContent = String(state.credits);
    if (pillEl) {
      pillEl.title = "Monthly: " + state.monthly + " · Permanent: " + state.permanent;
    }
    var banner = document.getElementById("cloud-verify-banner");
    if (banner && state.verified) banner.remove();
    updateCostAndShortage();
  }

  function fetchMe() {
    return fetch("/api/me", { credentials: "same-origin", cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (data) updateHeader(data);
        return data;
      })
      .catch(function () { return null; });
  }

  function syncBilling(force) {
    return fetch("/api/billing/sync", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ force: !!force })
    })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (data && data.balance) {
          var prevPro = state.isPro;
          state.isPro = !!data.active;
          state.credits = Number(data.balance.total) || 0;
          state.monthly = Number(data.balance.monthly) || 0;
          state.permanent = Number(data.balance.permanent) || 0;
          var countEl = document.getElementById("cloud-credits-count");
          var pillEl = document.getElementById("cloud-credits-pill");
          if (countEl) countEl.textContent = String(state.credits);
          if (pillEl) pillEl.title = "Monthly: " + state.monthly + " · Permanent: " + state.permanent;
          updateCostAndShortage();
          if (prevPro !== state.isPro) {
            window.location.reload();
          }
        }
        return data;
      })
      .catch(function () { return null; });
  }

  /* -------------------------------------------- proactive credit UX */
  var evalForm = document.getElementById("eval-form") || document.getElementById("ab-form");
  var isAb = !!(evalForm && evalForm.id === "ab-form");

  function computeRunCost() {
    var panelEl = document.getElementById("persona_count");
    var n = panelEl ? parseInt(panelEl.value, 10) || 12 : 12;
    if (!isAb) return n <= 12 ? 1 : 2;
    var sw = document.getElementById("swap_debias");
    var dual = !sw || sw.checked;
    if (n <= 12) return dual ? 3 : 2;
    return dual ? 5 : 4;
  }

  function blockReason() {
    if (!state.verified) {
      return {
        msg: "Verify your email address above to unlock your free trial credits and run evaluations.",
        showUpgrade: false
      };
    }
    var panelEl = document.getElementById("persona_count");
    var n = panelEl ? parseInt(panelEl.value, 10) || 12 : 12;
    if (!state.isPro && n > state.maxPersonas) {
      return {
        msg: "Free accounts support up to " + state.maxPersonas + " personas. Upgrade to Pro for panels up to 25.",
        showUpgrade: true
      };
    }
    var cost = computeRunCost();
    if (state.credits < cost) {
      return {
        msg: "This run costs " + cost + (cost === 1 ? " credit" : " credits") +
          ", and you have " + state.credits + " remaining.",
        showUpgrade: !state.isPro
      };
    }
    return null;
  }

  function updateCostAndShortage() {
    if (!evalForm) return;
    var cost = computeRunCost();
    var summary = document.getElementById("run-summary");
    if (summary) {
      var base = (summary.textContent || "").replace(/\s*·\s*Cost:\s*\d+\s*credits?$/i, "").trim();
      var costTxt = "Cost: " + cost + (cost === 1 ? " credit" : " credits");
      summary.textContent = base ? base + " · " + costTxt : costTxt;
    }

    var shortage = document.getElementById("cloud-shortage");
    var shortageMsg = document.getElementById("cloud-shortage-msg");
    var shortageBtn = document.getElementById("cloud-shortage-upgrade");
    var submitBtn = document.getElementById("submit-btn");
    var blocked = blockReason();

    if (blocked) {
      if (shortage && shortageMsg) {
        shortageMsg.textContent = blocked.msg;
        if (shortageBtn) shortageBtn.hidden = !blocked.showUpgrade;
        shortage.hidden = false;
      }
      if (submitBtn) submitBtn.disabled = true;
      return;
    }

    if (shortage) shortage.hidden = true;
    if (submitBtn && evalForm.getAttribute("data-provider-missing") !== "true") {
      submitBtn.disabled = false;
    }
  }

  if (evalForm) {
    evalForm.addEventListener("change", function () { window.setTimeout(updateCostAndShortage, 0); });
    evalForm.addEventListener("input", function () { window.setTimeout(updateCostAndShortage, 0); });
    // Preserve live cost suffix when clicking one-click sample buttons (which mutate DOM directly).
    var sampleBtns = [document.getElementById("load-sample-btn"), document.getElementById("load-ab-sample-btn")];
    sampleBtns.forEach(function (sb) {
      if (sb) sb.addEventListener("click", function () { window.setTimeout(updateCostAndShortage, 0); });
    });
    // Capture-phase submit guard runs BEFORE app.js hides the form or starts pending spinner.
    evalForm.addEventListener("submit", function (e) {
      var blocked = blockReason();
      if (blocked) {
        e.preventDefault();
        e.stopImmediatePropagation();
        updateCostAndShortage();
        showToast(blocked.msg, "err");
      }
    }, true);
    window.setTimeout(updateCostAndShortage, 0);
  }

  /* -------------------------------------------------- action buttons */
  document.addEventListener("click", function (e) {
    var target = e.target && e.target.closest ? e.target.closest("[data-cloud-action]") : null;
    if (!target) return;
    var action = target.getAttribute("data-cloud-action");

    if (action === "checkout") {
      if (billingBusy) return;
      if (!state.verified) {
        showToast("Please verify your email address before upgrading.", "err");
        return;
      }
      billingBusy = true;
      target.disabled = true;
      fetch("/api/billing/checkout", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" }
      })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
        .then(function (res) {
          if (!res.ok) throw new Error(res.data.message || res.data.error || "Checkout unavailable.");
          if (res.data.alreadyActive) {
            showToast("Your Pro subscription is already active!", "ok");
            window.setTimeout(function () { window.location.reload(); }, 900);
            return;
          }
          if (res.data.url && /^https?:\/\//i.test(res.data.url)) {
            window.location.href = res.data.url;
          } else {
            throw new Error("Invalid checkout URL returned.");
          }
        })
        .catch(function (err) {
          showToast(err.message || "Could not start checkout.", "err");
          billingBusy = false;
          target.disabled = false;
        });
      return;
    }

    if (action === "portal") {
      if (billingBusy) return;
      billingBusy = true;
      target.disabled = true;
      fetch("/api/billing/portal", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" }
      })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
        .then(function (res) {
          if (!res.ok || !res.data.url || !/^https?:\/\//i.test(res.data.url)) {
            throw new Error("Billing portal unavailable.");
          }
          try { sessionStorage.setItem(PORTAL_RETURN_KEY, "1"); } catch (err) {}
          window.location.href = res.data.url;
        })
        .catch(function (err) {
          showToast(err.message || "Could not open billing portal.", "err");
          billingBusy = false;
          target.disabled = false;
        });
      return;
    }

    if (action === "resend-verify") {
      target.disabled = true;
      fetch("/api/auth/send-verification-email", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: state.email, callbackURL: window.location.origin + "/" })
      })
        .then(function (r) {
          if (!r.ok) throw new Error("Could not resend verification email.");
          showToast("Verification email sent to " + state.email + ".", "ok");
        })
        .catch(function (err) { showToast(err.message || "Resend failed.", "err"); })
        .finally(function () { target.disabled = false; });
      return;
    }

    if (action === "check-verify") {
      target.disabled = true;
      fetchMe().then(function (me) {
        if (me && me.user && me.user.emailVerified) {
          showToast("Email verified! Your trial credits are ready.", "ok");
          window.setTimeout(function () { window.location.reload(); }, 600);
        } else {
          showToast("Not verified yet — click the link in your inbox and retry.", "err");
          target.disabled = false;
        }
      });
      return;
    }

    if (action === "signout") {
      target.disabled = true;
      try {
        sessionStorage.removeItem(BG_SYNC_KEY);
        sessionStorage.removeItem(PORTAL_RETURN_KEY);
      } catch (err) {}
      fetch("/api/auth/sign-out", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: "{}"
      })
        .catch(function () {})
        .finally(function () { window.location.replace("/auth"); });
    }
  });

  /* ------------------------------------ dual-path return & bg sync */
  var params = new URLSearchParams(window.location.search);
  var billingParam = params.get("billing");
  if (billingParam === "success") {
    showToast("Confirming your Pro subscription…", "ok");
    if (window.history && window.history.replaceState) {
      params.delete("billing");
      var cleanUrl = window.location.pathname + (params.toString() ? "?" + params.toString() : "");
      window.history.replaceState({}, "", cleanUrl);
    }
    syncBilling(true).then(function (res) {
      if (!res || !res.active) {
        window.setTimeout(function () {
          syncBilling(true).then(function () { fetchMe(); });
        }, 2500);
      } else {
        showToast("Pro subscription active! Monthly credits added.", "ok");
      }
    });
  } else if (billingParam === "canceled") {
    showToast("Checkout canceled. No charges were made.", "");
    if (window.history && window.history.replaceState) {
      params.delete("billing");
      var cleanCancel = window.location.pathname + (params.toString() ? "?" + params.toString() : "");
      window.history.replaceState({}, "", cleanCancel);
    }
  }

  function checkPortalReturn() {
    var flag = null;
    try { flag = sessionStorage.getItem(PORTAL_RETURN_KEY); } catch (err) {}
    if (flag === "1") {
      try { sessionStorage.removeItem(PORTAL_RETURN_KEY); } catch (err) {}
      syncBilling(true);
    }
  }
  checkPortalReturn();
  window.addEventListener("focus", checkPortalReturn);

  // One-shot background sync per tab session (reset on sign-out).
  var bgDone = false;
  try { bgDone = sessionStorage.getItem(BG_SYNC_KEY) === "1"; } catch (err) {}
  if (!bgDone && billingParam !== "success") {
    try { sessionStorage.setItem(BG_SYNC_KEY, "1"); } catch (err) {}
    syncBilling(false);
  }
})();
