/* AdTestPro client behavior. Own-file only: no inline handlers, no remote deps. */
(function () {
  "use strict";

  /* ---------------------------------------------------------- theme */
  var themeBtn = document.getElementById("theme-toggle");
  if (themeBtn) {
    var syncPressed = function () {
      themeBtn.setAttribute("aria-pressed", document.documentElement.classList.contains("dark"));
    };
    syncPressed();
    themeBtn.addEventListener("click", function () {
      var dark = document.documentElement.classList.toggle("dark");
      try { localStorage.setItem("adtestpro-theme", dark ? "dark" : "light"); } catch (e) { /* private mode */ }
      syncPressed();
    });
  }

  /* ------------------------------------------------- form behaviors */
  var form = document.getElementById("eval-form") || document.getElementById("ab-form");
  if (form) {
  var isAbForm = form.id === "ab-form";

  var fileInput = document.getElementById("image");
  var preview = document.getElementById("image-preview");
  var previewImg = document.getElementById("image-preview-img");
  var previewMeta = document.getElementById("image-preview-meta");
  var fileInfo = document.getElementById("file-info");
  var errorBox = document.getElementById("form-summary");
  var submitBtn = document.getElementById("submit-btn");
  var pending = document.getElementById("pending");
  var elapsed = document.getElementById("pending-elapsed");
  var summarySlot = document.getElementById("run-summary");
  var MAX_BYTES = 15 * 1024 * 1024;

  function wireFileSlot(inputEl, prevEl, imgEl, metaEl, infoEl) {
    if (!inputEl) return { setNotice: function () {}, show: function () {}, hide: function () {} };
    function setNotice(msg) {
      if (!infoEl) return;
      infoEl.textContent = msg;
      infoEl.hidden = !msg;
    }
    function show(f) {
      if (!prevEl || !imgEl || !metaEl) return;
      imgEl.src = URL.createObjectURL(f);
      metaEl.innerHTML = "";
      var name = document.createElement("strong");
      name.textContent = f.name;
      metaEl.appendChild(name);
      metaEl.appendChild(document.createTextNode(
        " — " + (f.size / 1048576).toFixed(2) + " MB" +
        (f.size > 4 * 1024 * 1024 ? " (large files upload slower)" : "")));
      prevEl.classList.add("is-visible");
    }
    function hide() {
      if (!prevEl) return;
      prevEl.classList.remove("is-visible");
      if (imgEl) imgEl.src = "";
    }
    inputEl.addEventListener("change", function (e) {
      var f = e.target.files && e.target.files[0];
      if (!f) { hide(); return; }
      if (f.type !== "image/png" && f.type !== "image/jpeg") {
        setNotice("Please select a PNG or JPEG image.");
        e.target.value = "";
        hide();
        return;
      }
      if (f.size > MAX_BYTES) {
        setNotice("File exceeds the 15MB limit.");
        e.target.value = "";
        hide();
        return;
      }
      setNotice("");
      show(f);
    });
    return { setNotice: setNotice, show: show, hide: hide };
  }

  var slotSingle = wireFileSlot(fileInput, preview, previewImg, previewMeta, fileInfo);
  var fileInputA = document.getElementById("image_a");
  var fileInputB = document.getElementById("image_b");
  var slotA = wireFileSlot(
    fileInputA,
    document.getElementById("image-preview-a"),
    document.getElementById("image-preview-img-a"),
    document.getElementById("image-preview-meta-a"),
    document.getElementById("file-info-a")
  );
  var slotB = wireFileSlot(
    fileInputB,
    document.getElementById("image-preview-b"),
    document.getElementById("image-preview-img-b"),
    document.getElementById("image-preview-meta-b"),
    document.getElementById("file-info-b")
  );

  function setFileNotice(msg) { slotSingle.setNotice(msg); }
  function showPreview(f) { slotSingle.show(f); }

  /* question limit: explain instead of silently undoing */
  var boxes = Array.prototype.slice.call(
    form.querySelectorAll('input[type="checkbox"][name="question_ids"]'));
  boxes.forEach(function (b) {
    b.addEventListener("change", function () {
      var checked = form.querySelectorAll('input[name="question_ids"]:checked').length;
      if (checked > 5) {
        b.checked = false;
        setFieldError(b, "Up to 5 questions per run. Unselect one to add another.");
      } else {
        clearFieldError(b);
      }
      updateSummary();
    });
  });

  /* run summary near the CTA */
  function updateSummary() {
    if (!summarySlot) return;
    var checked = form.querySelectorAll('input[name="question_ids"]:checked').length;
    var panel = document.getElementById("persona_count");
    var n = panel ? parseInt(panel.value, 10) || 0 : 0;
    var parts = [];
    if (isAbForm) parts.push("A vs B");
    parts.push(checked ? checked + (checked === 1 ? " question" : " questions") : "no questions");
    if (n >= 1 && n <= 25) parts.push("panel of " + n);
    if (isAbForm) {
      var sw = document.getElementById("swap_debias");
      parts.push(sw && sw.checked ? "dual-pass swap" : "counterbalanced single-pass");
    }
    summarySlot.textContent = parts.length ? parts.join(" · ") : "";
  }
  form.addEventListener("change", updateSummary);
  updateSummary();

  /* one-click sample brief + bundled sample creative for fast first-run exploration */
  var sampleBtn = document.getElementById("load-sample-btn");
  if (sampleBtn) {
    sampleBtn.addEventListener("click", function () {
      var sample = {
        creative_kind: "image",
        campaign_objective: "Drive starter-pack trial signups from paid social ads",
        product_description: "Cold-brew coffee concentrate delivered monthly in recyclable glass bottles; makes 16 iced coffees in 10 seconds with zero brewing equipment.",
        age_min: "25",
        age_max: "40",
        location: "Austin, Texas, USA",
        interests: "specialty coffee, remote work, fitness, sustainability",
        pain_points: "expensive daily cafe runs, rushed mornings, watery instant coffee",
        category_familiarity: "regular",
        price_sensitivity: "medium",
        brand_familiarity: "unaware",
        gender_constraint: "",
        persona_count: "12"
      };
      Object.keys(sample).forEach(function (id) {
        var el = document.getElementById(id);
        if (el) el.value = sample[id];
      });
      var sampleQs = { attention: true, clarity: true, relevance: true, credibility: true };
      boxes.forEach(function (b) { b.checked = !!sampleQs[b.value]; });
      form.querySelectorAll("[aria-invalid]").forEach(clearFieldError);
      if (errorBox) errorBox.hidden = true;
      updateSummary();

      if (fileInput && typeof DataTransfer !== "undefined" && typeof fetch === "function") {
        sampleBtn.disabled = true;
        fetch("/static/sample-ad.jpg", { cache: "force-cache" })
          .then(function (r) {
            if (!r.ok) throw new Error("HTTP " + r.status);
            return r.blob();
          })
          .then(function (blob) {
            var file = new File([blob], "northbrew-sample-ad.jpg", { type: "image/jpeg" });
            var dt = new DataTransfer();
            dt.items.add(file);
            fileInput.files = dt.files;
            clearFieldError(fileInput);
            setFileNotice("");
            showPreview(file);
          })
          .catch(function () {
            setFileNotice("Sample brief loaded — attach any PNG or JPEG creative to run.");
            fileInput.focus();
          })
          .finally(function () {
            sampleBtn.disabled = false;
          });
      } else if (fileInput && !fileInput.files.length) {
        setFileNotice("Sample brief loaded — attach any PNG or JPEG creative to run.");
        fileInput.focus();
      }
    });
  }

  /* one-click sample A/B test: fills brief + attaches both Northbrew sample creatives */
  var abSampleBtn = document.getElementById("load-ab-sample-btn");
  if (abSampleBtn) {
    abSampleBtn.addEventListener("click", function () {
      var sample = {
        creative_kind: "image",
        label_a: "Control — Skip the $6 line",
        label_b: "Challenger — 4.9★ + Guarantee",
        campaign_objective: "Drive starter-pack trial signups from paid social ads",
        product_description: "Cold-brew coffee concentrate delivered in recyclable glass bottles; makes 16 iced coffees in 10 seconds with zero brewing equipment.",
        age_min: "25",
        age_max: "40",
        location: "Austin, Texas, USA",
        interests: "specialty coffee, remote work, fitness, sustainability",
        pain_points: "expensive daily cafe runs, rushed mornings, watery instant coffee",
        category_familiarity: "regular",
        price_sensitivity: "medium",
        brand_familiarity: "unaware",
        gender_constraint: "",
        persona_count: "12"
      };
      Object.keys(sample).forEach(function (id) {
        var el = document.getElementById(id);
        if (el) el.value = sample[id];
      });
      var sw = document.getElementById("swap_debias");
      if (sw) sw.checked = true;
      var sampleQs = { attention: true, clarity: true, relevance: true, credibility: true };
      boxes.forEach(function (b) { b.checked = !!sampleQs[b.value]; });
      form.querySelectorAll("[aria-invalid]").forEach(clearFieldError);
      if (errorBox) errorBox.hidden = true;
      updateSummary();

      function attachSample(url, fname, inputEl, slot) {
        return fetch(url, { cache: "force-cache" })
          .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.blob(); })
          .then(function (blob) {
            var f = new File([blob], fname, { type: "image/jpeg" });
            var dt = new DataTransfer();
            dt.items.add(f);
            inputEl.files = dt.files;
            clearFieldError(inputEl);
            slot.setNotice("");
            slot.show(f);
          });
      }

      if (fileInputA && fileInputB && typeof DataTransfer !== "undefined" && typeof fetch === "function") {
        abSampleBtn.disabled = true;
        Promise.all([
          attachSample("/static/sample-ad.jpg", "northbrew-control-a.jpg", fileInputA, slotA),
          attachSample("/static/sample-ad-b.jpg", "northbrew-challenger-b.jpg", fileInputB, slotB)
        ])
          .catch(function () {
            slotA.setNotice("Sample brief loaded — attach Creative A & B PNG/JPEG files to run.");
          })
          .finally(function () {
            abSampleBtn.disabled = false;
          });
      }
    });
  }

  /* field errors */
  function setFieldError(control, msg) {
    control.setAttribute("aria-invalid", "true");
    var holder = control.closest(".field, .choice, fieldset");
    if (!holder) return;
    var out = holder.querySelector(".field__error");
    if (!out) {
      out = document.createElement("p");
      out.className = "field__error";
      holder.appendChild(out);
    }
    out.textContent = msg;
  }

  function clearFieldError(control) {
    control.removeAttribute("aria-invalid");
    var holder = control.closest(".field, .choice, fieldset");
    if (!holder) return;
    var out = holder.querySelector(".field__error");
    if (out) out.remove();
  }

  /* validation parity with the server */
  function validate() {
    var errs = [];

    function flag(el, msg) {
      errs.push({ el: el, msg: msg });
      setFieldError(el, msg);
    }

    form.querySelectorAll("[aria-invalid]").forEach(clearFieldError);

    if (fileInput && !fileInput.files.length) {
      flag(fileInput, "Attach the ad image (PNG or JPEG).");
    }
    if (fileInputA && !fileInputA.files.length) {
      flag(fileInputA, "Attach Creative A (PNG or JPEG).");
    }
    if (fileInputB && !fileInputB.files.length) {
      flag(fileInputB, "Attach Creative B (PNG or JPEG).");
    }
    var ageMin = document.getElementById("age_min");
    var ageMax = document.getElementById("age_max");
    var mn = ageMin ? parseInt(ageMin.value, 10) : NaN;
    var mx = ageMax ? parseInt(ageMax.value, 10) : NaN;
    if (ageMin && (isNaN(mn) || mn < 13 || mn > 100)) flag(ageMin, "Min age must be 13–100.");
    if (ageMax && (isNaN(mx) || mx < 13 || mx > 100)) flag(ageMax, "Max age must be 13–100.");
    if (!isNaN(mn) && !isNaN(mx) && mn > mx) flag(ageMax, "Max age must be ≥ min age.");

    var required = ["product_description", "campaign_objective", "location", "interests", "pain_points"];
    required.forEach(function (id) {
      var el = document.getElementById(id);
      if (el && !el.value.trim()) flag(el, "This field is required.");
    });

    if (!form.querySelector('input[name="question_ids"]:checked')) {
      var first = boxes[0];
      if (first) flag(first, "Select at least one question.");
    }
    var pc = document.getElementById("persona_count");
    if (pc) {
      var n = parseInt(pc.value, 10);
      if (isNaN(n) || n < 1 || n > 25) flag(pc, "Panel size must be 1–25.");
    }
    return errs;
  }

  function renderErrorSummary(errs) {
    if (!errorBox) return;
    errorBox.innerHTML = "";
    var p = document.createElement("p");
    p.className = "alert__title";
    p.textContent = errs.length === 1
      ? "1 field needs attention"
      : errs.length + " fields need attention";
    errorBox.appendChild(p);
    var ul = document.createElement("ul");
    errs.forEach(function (e, i) {
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.href = "#";
      a.textContent = e.msg;
      a.addEventListener("click", function (ev) {
        ev.preventDefault();
        e.el.focus();
      });
      li.appendChild(a);
      ul.appendChild(li);
      e.el.setAttribute("aria-invalid", "true");
    });
    errorBox.appendChild(ul);
    errorBox.hidden = false;
  }

  form.addEventListener("submit", function (e) {
    var errs = validate();
    if (errs.length) {
      e.preventDefault();
      renderErrorSummary(errs);
      var first = errorBox && errorBox.querySelector("a");
      if (first) first.focus();
      return;
    }
    if (errorBox) errorBox.hidden = true;
    /* honest pending state: no stage claims, single announcement, focus moved */
    if (submitBtn) submitBtn.disabled = true;
    form.hidden = true;
    if (pending) {
      /* Sync synthetic panel seat count to the submitted panel_count */
      var panelInput = document.getElementById("persona_count");
      var nSeats = panelInput ? Math.max(1, Math.min(25, parseInt(panelInput.value, 10) || 12)) : 12;
      var seatHost = pending.querySelector("[data-panel-seats]");
      if (seatHost) {
        seatHost.innerHTML = "";
        for (var si = 1; si <= nSeats; si++) {
          var s = document.createElement("span");
          s.className = "seat " + (si === 1 ? "seat--active" : "seat--waiting");
          s.setAttribute("data-seat", String(si));
          s.title = "Persona P" + si;
          var sid = document.createElement("span");
          sid.className = "seat__id";
          sid.textContent = "P" + si;
          s.appendChild(sid);
          seatHost.appendChild(s);
        }
      }
      pending.classList.add("is-visible");
      var h = pending.querySelector(".pending__title");
      if (h) {
        h.setAttribute("id", "pending-title");
        h.setAttribute("tabindex", "-1");
        h.focus();
      }
    }
    if (elapsed) {
      var t0 = Date.now();
      setInterval(function () {
        elapsed.textContent = Math.floor((Date.now() - t0) / 1000) + "s elapsed";
      }, 1000);
    }
  });
  } /* end if (form) */

  /* ----------------------------------------- bounded persona probe */
  var probeDataEl = document.getElementById("probe-data");
  var probeDrawer = document.getElementById("probe-drawer");
  var probeBackdrop = document.getElementById("probe-backdrop");
  if (probeDataEl && probeDrawer && probeBackdrop) {
    var probeData = null;
    try { probeData = JSON.parse(probeDataEl.textContent || "{}"); } catch (e) { probeData = null; }
    if (probeData && probeData.personas) {
      var probeTitle = document.getElementById("probe-title");
      var probeMeta = document.getElementById("probe-meta");
      var probeContext = document.getElementById("probe-context");
      var probeThread = document.getElementById("probe-thread");
      var probeForm = document.getElementById("probe-form");
      var probeInput = document.getElementById("probe-input");
      var probeSend = document.getElementById("probe-send");
      var probeTurns = document.getElementById("probe-turns");
      var probeError = document.getElementById("probe-error");
      var probeClose = document.getElementById("probe-close");
      var probeStarters = document.getElementById("probe-starters");
      var maxTurns = probeData.max_turns || 5;
      var sessions = {};
      var currentId = null;
      var lastTrigger = null;
      var busy = false;

      var shiftLabels = {
        unchanged: "Stance unchanged",
        slightly_more_open: "Slightly more open",
        more_skeptical: "More skeptical"
      };

      function getSession(pid) {
        if (!sessions[pid]) sessions[pid] = { history: [], entries: [] };
        return sessions[pid];
      }

      function userTurnCount(sess) {
        var n = 0;
        for (var i = 0; i < sess.history.length; i++) {
          if (sess.history[i].role === "user") n++;
        }
        return n;
      }

      function setProbeError(msg) {
        if (!probeError) return;
        probeError.textContent = msg || "";
        probeError.hidden = !msg;
      }

      function renderContext(p) {
        probeContext.innerHTML = "";
        if (probeData.experiment_type === "ab_test") {
          var pick = document.createElement("p");
          pick.className = "small";
          var b0 = document.createElement("strong");
          b0.textContent = "Head-to-head pick: ";
          pick.appendChild(b0);
          var pickTxt = p.choice_label || p.choice || "Tie";
          if (p.position_consistent === false) pickTxt += " (order-flipped → forced tie)";
          pick.appendChild(document.createTextNode(pickTxt));
          probeContext.appendChild(pick);

          if (p.answers_a && p.answers_b) {
            var mapA = {};
            p.answers_a.forEach(function (a) { mapA[a.question_id] = a; });
            var rowAb = document.createElement("div");
            rowAb.className = "probe-scores";
            p.answers_b.forEach(function (ab) {
              var aa = mapA[ab.question_id];
              var ra = aa && aa.rating !== null ? aa.rating : "NEI";
              var rb = ab.rating !== null ? ab.rating : "NEI";
              var chip = document.createElement("span");
              chip.className = "chip";
              chip.textContent = ab.label + ": A " + ra + " → B " + rb;
              rowAb.appendChild(chip);
            });
            probeContext.appendChild(rowAb);
          }
        } else if (p.answers && p.answers.length) {
          var row = document.createElement("div");
          row.className = "probe-scores";
          p.answers.forEach(function (a) {
            var chip = document.createElement("span");
            chip.className = "chip" + (a.rating !== null && a.rating <= 2 ? " chip--warn" : "");
            chip.textContent = a.label + ": " + (a.rating === null ? "NEI" : a.rating + "/5");
            row.appendChild(chip);
          });
          probeContext.appendChild(row);
        }
        if (p.objections && p.objections.length) {
          var obj = document.createElement("p");
          obj.className = "small";
          var b1 = document.createElement("strong");
          b1.textContent = "Objections: ";
          obj.appendChild(b1);
          obj.appendChild(document.createTextNode(p.objections.join("; ")));
          probeContext.appendChild(obj);
        }
        if (p.proof_needs && p.proof_needs.length) {
          var pf = document.createElement("p");
          pf.className = "small";
          var b2 = document.createElement("strong");
          b2.textContent = "Proof needs: ";
          pf.appendChild(b2);
          pf.appendChild(document.createTextNode(p.proof_needs.join("; ")));
          probeContext.appendChild(pf);
        }
      }

      function renderThread(pid) {
        var sess = getSession(pid);
        probeThread.innerHTML = "";
        if (!sess.entries.length) {
          var empty = document.createElement("p");
          empty.className = "small muted probe-empty";
          empty.textContent = "Pick a diagnostic prompt above or ask why this buyer scored the ad the way they did.";
          probeThread.appendChild(empty);
        } else {
          sess.entries.forEach(function (item) {
            var box = document.createElement("div");
            box.className = "probe-msg probe-msg--" + item.role;
            var body = document.createElement("p");
            body.textContent = item.content;
            box.appendChild(body);
            if (item.role === "persona") {
              var meta = document.createElement("div");
              meta.className = "probe-msg__meta";
              if (item.persona_driver) {
                var drv = document.createElement("span");
                drv.textContent = "Driven by: " + item.persona_driver;
                drv.title = "The persona objection, proof need, or stance behind this response";
                meta.appendChild(drv);
              }
              if (item.stance_shift) {
                var sh = document.createElement("span");
                sh.className = "chip";
                sh.textContent = shiftLabels[item.stance_shift] || item.stance_shift;
                sh.title = "Directional read on whether your follow-up eased skepticism — saved report scores stay frozen";
                meta.appendChild(sh);
              }
              if (item.cited_evidence_ids && item.cited_evidence_ids.length) {
                item.cited_evidence_ids.forEach(function (eid) {
                  var a = document.createElement("a");
                  a.className = "ref";
                  a.href = "#obs-" + eid;
                  a.textContent = eid;
                  a.addEventListener("click", function () { closeProbe(); });
                  meta.appendChild(a);
                });
              }
              if (meta.childNodes.length) box.appendChild(meta);
            }
            probeThread.appendChild(box);
          });
        }
        probeThread.scrollTop = probeThread.scrollHeight;
        syncControls(pid);
      }

      function syncControls(pid) {
        var used = userTurnCount(getSession(pid));
        var exhausted = used >= maxTurns;
        var blocked = !probeData.ready || exhausted || busy;
        probeTurns.textContent = exhausted
          ? used + " of " + maxTurns + " turns — limit reached (re-run to test a revised creative)"
          : used + " of " + maxTurns + " turns";
        probeInput.disabled = blocked;
        probeSend.disabled = blocked;
        if (probeStarters) {
          probeStarters.querySelectorAll("button").forEach(function (btn) {
            btn.disabled = blocked;
          });
        }
        if (!probeData.ready) {
          setProbeError("Provider not configured — add an API key in Settings to probe personas.");
        }
      }

      function openProbe(pid, trigger) {
        var p = probeData.personas[pid];
        if (!p) return;
        currentId = pid;
        lastTrigger = trigger || document.activeElement;
        probeTitle.textContent = p.id + " · " + p.segment;
        var bits = [p.stance];
        if (p.price_sensitivity) bits.push(p.price_sensitivity + " price sensitivity");
        if (p.category_familiarity) bits.push(p.category_familiarity + " familiarity");
        if (probeData.experiment_type === "ab_test") {
          if (p.mean_a !== null && p.mean_a !== undefined && p.mean_b !== null && p.mean_b !== undefined) {
            bits.push("A " + Number(p.mean_a).toFixed(2) + " vs B " + Number(p.mean_b).toFixed(2));
          }
        } else if (p.mean !== null && p.mean !== undefined) {
          bits.push("mean " + Number(p.mean).toFixed(2));
        }
        probeMeta.textContent = bits.join(" · ");
        setProbeError("");
        renderContext(p);
        renderThread(pid);
        probeBackdrop.hidden = false;
        probeDrawer.hidden = false;
        document.body.classList.add("has-probe-open");
        if (!probeInput.disabled) probeInput.focus();
        else if (probeClose) probeClose.focus();
      }

      function closeProbe() {
        probeDrawer.hidden = true;
        probeBackdrop.hidden = true;
        document.body.classList.remove("has-probe-open");
        if (lastTrigger && typeof lastTrigger.focus === "function") lastTrigger.focus();
      }

      function sendProbe(text) {
        if (!currentId || busy) return;
        var msg = (text || "").trim();
        if (!msg) return;
        var pid = currentId;
        var sess = getSession(pid);
        if (userTurnCount(sess) >= maxTurns) return;

        busy = true;
        setProbeError("");
        var prior = sess.history.slice();
        sess.entries.push({ role: "user", content: msg });
        sess.entries.push({ role: "pending", content: "Thinking in character…" });
        probeInput.value = "";
        renderThread(pid);

        fetch("/api/runs/" + encodeURIComponent(probeData.evaluation_id) + "/probe", {
          method: "POST",
          headers: { "Content-Type": "application/json", "Accept": "application/json" },
          body: JSON.stringify({ persona_id: pid, message: msg, history: prior })
        })
          .then(function (r) {
            return r.json().catch(function () { return {}; }).then(function (data) {
              if (!r.ok) throw new Error(data.detail || "Probe failed (" + r.status + ")");
              return data;
            });
          })
          .then(function (data) {
            sess.entries.pop();
            sess.history.push({ role: "user", content: msg });
            sess.history.push({ role: "persona", content: data.reply });
            sess.entries.push({
              role: "persona",
              content: data.reply,
              persona_driver: data.persona_driver,
              stance_shift: data.stance_shift,
              cited_evidence_ids: data.cited_evidence_ids || []
            });
          })
          .catch(function (err) {
            sess.entries.pop();
            sess.entries.pop();
            probeInput.value = msg;
            setProbeError(err.message || "Could not reach the provider.");
          })
          .finally(function () {
            busy = false;
            if (currentId === pid) renderThread(pid);
          });
      }

      document.querySelectorAll("[data-probe-persona]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          openProbe(btn.getAttribute("data-probe-persona"), btn);
        });
      });

      if (probeStarters) {
        probeStarters.querySelectorAll("[data-probe-prompt]").forEach(function (btn) {
          btn.addEventListener("click", function () {
            sendProbe(btn.getAttribute("data-probe-prompt"));
          });
        });
        probeStarters.querySelectorAll("[data-probe-prefill]").forEach(function (btn) {
          btn.addEventListener("click", function () {
            var tpl = btn.getAttribute("data-probe-prefill") || "";
            probeInput.value = tpl;
            probeInput.focus();
            var idx = tpl.indexOf('""');
            if (idx !== -1 && probeInput.setSelectionRange) {
              probeInput.setSelectionRange(idx + 1, idx + 1);
            }
          });
        });
      }

      probeForm.addEventListener("submit", function (e) {
        e.preventDefault();
        sendProbe(probeInput.value);
      });
      probeInput.addEventListener("keydown", function (e) {
        if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
          e.preventDefault();
          sendProbe(probeInput.value);
        }
      });
      if (probeClose) probeClose.addEventListener("click", closeProbe);
      probeBackdrop.addEventListener("click", closeProbe);
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && !probeDrawer.hidden) closeProbe();
      });
    }
  }

  /* ------------------------------------ settings: live primary model badge sync */
  var primaryInput = document.getElementById("model");
  var poolCards = document.querySelectorAll("[data-pool-model]");
  if (primaryInput && poolCards.length) {
    var defaultModel = primaryInput.getAttribute("placeholder") || "";
    function syncPrimaryCards() {
      var explicit = (primaryInput.value || "").trim();
      var effective = explicit || defaultModel;
      poolCards.forEach(function (card) {
        var mid = card.getAttribute("data-pool-model") || "";
        var isPrimary = !!effective && mid === effective;
        card.classList.toggle("pool-card--primary", isPrimary);
        var badge = card.querySelector("[data-primary-badge]");
        var btn = card.querySelector("[data-set-primary]");
        if (badge) {
          badge.hidden = !isPrimary;
          badge.textContent = isPrimary && !explicit ? "Primary model (default)" : "Primary model";
        }
        if (btn) btn.hidden = isPrimary;
      });
    }
    primaryInput.addEventListener("input", syncPrimaryCards);
  }

  /* -------------------------------- interactive synthetic-audience loader */
  var METHOD_NOTES = [
    {
      title: "Coverage panels, not \"average users\"",
      body: "AdTestPro builds distinct buyer personas across your interests, pain points, and skepticism levels so real objections surface instead of flattening into one polite average."
    },
    {
      title: "Grounded evidence IDs (o1, o2…)",
      body: "Before any persona scores your ad, the visual creative is extracted into observable facts with IDs. Every score and theme must cite only visible evidence."
    },
    {
      title: "Why disagreement widens ranges",
      body: "Polarizing creatives often look mediocre under plain averages. When your panel splits, AdTestPro flags high disagreement and preserves minority objections."
    },
    {
      title: "Position-swap debiasing (Zheng et al.)",
      body: "In A/B tests, every persona evaluates both (A,B) and (B,A) blinded as Option 1 and Option 2. Order flips become ties and report position consistency."
    },
    {
      title: "Multi-vendor scoring pools",
      body: "Rotating personas across OpenAI, Anthropic, Zhipu, and DeepSeek models cancels single-vendor family bias inside paired comparisons."
    },
    {
      title: "Frozen Python math, zero LLM arithmetic",
      body: "Every mean, standard deviation, Sign test, Wilcoxon p-value, and Holm-Bonferroni correction is computed deterministically in Python — synthesis cannot move a number."
    },
    {
      title: "Non-sycophantic Persona Probes",
      body: "Once your report loads, open any persona card to ask follow-up questions. Replies stay anchored to their frozen scores, objections, and proof needs."
    },
    {
      title: "Experimental creative-screening signal",
      body: "Use synthetic panels to catch unclear claims, weak hooks, and missing proof in minutes before spending media budget or running human research."
    }
  ];

  var STAGE_STEP_FLASH = {
    RECEIVED: 0, VALIDATED: 0,
    PERSONAS_READY: 1,
    EXTRACTION_READY: 2, RESPONSES_READY: 2,
    AGGREGATED: 3,
    REVIEWED: 4, COMPLETE: 4
  };
  var STAGE_STEP_AB = {
    RECEIVED: 0, VALIDATED: 0,
    PERSONAS_READY: 1, EXTRACTING_CREATIVES: 1,
    EXTRACTIONS_READY: 2, SCORING_A: 2,
    SCORING_B: 3,
    POINTWISE_READY: 4, COMPARING_PAIRWISE: 4, PAIRWISE_READY: 4,
    STATS_COMPUTED: 5,
    SYNTHESIZING: 6, REVIEWED: 6, COMPLETE: 6
  };
  var POST_SCORING_STAGES = {
    RESPONSES_READY: true, AGGREGATED: true, PAIRWISE_READY: true,
    STATS_COMPUTED: true, SYNTHESIZING: true, REVIEWED: true, COMPLETE: true
  };

  function updatePanelRoom(root, stage, done, total) {
    if (!root) return;
    var isAb = root.getAttribute("data-is-ab") === "1";
    var stepMap = isAb ? STAGE_STEP_AB : STAGE_STEP_FLASH;
    var activeStep = typeof stepMap[stage] === "number" ? stepMap[stage] : 0;

    var pills = root.querySelectorAll("[data-stage-step]");
    pills.forEach(function (pill, idx) {
      pill.classList.toggle("is-done", idx < activeStep);
      pill.classList.toggle("is-active", idx === activeStep);
    });

    var seats = root.querySelectorAll("[data-seat]");
    var finishedScoring = !!POST_SCORING_STAGES[stage];
    var doneCount = finishedScoring ? seats.length : Math.max(0, Number(done) || 0);
    seats.forEach(function (seat, idx) {
      var num = idx + 1;
      seat.classList.remove("seat--done", "seat--active", "seat--waiting");
      if (num <= doneCount) {
        seat.classList.add("seat--done");
      } else if (!finishedScoring && (num === doneCount + 1 || (doneCount === 0 && total > 0 && num === 1))) {
        seat.classList.add("seat--active");
      } else {
        seat.classList.add("seat--waiting");
      }
    });
  }

  document.querySelectorAll("[data-loader-deck]").forEach(function (deck) {
    var tabs = deck.querySelectorAll("[data-deck-tab]");
    var panes = deck.querySelectorAll("[data-deck-pane]");
    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var target = tab.getAttribute("data-deck-tab");
        tabs.forEach(function (t) {
          t.setAttribute("aria-selected", t === tab ? "true" : "false");
        });
        panes.forEach(function (p) {
          p.hidden = p.getAttribute("data-deck-pane") !== target;
        });
      });
    });

    /* Predict the panel */
    var isAbDeck = deck.getAttribute("data-is-ab") === "1";
    var evalId = (deck.getAttribute("data-eval-id") || "").trim();
    var storageKey = evalId ? ("adtestpro.pred." + evalId) : "adtestpro.pred.latest";
    var choiceBtns = deck.querySelectorAll(".predict-chip");
    var slider = deck.querySelector("[data-predict-mean]");
    var sliderOut = deck.querySelector("[data-predict-mean-out]");
    var saveBtn = deck.querySelector("[data-predict-save]");
    var statusEl = deck.querySelector("[data-predict-status]");
    var selectedChoice = "";

    function applyChoice(val) {
      selectedChoice = val || "";
      choiceBtns.forEach(function (b) {
        var v = b.getAttribute("data-predict-winner") || b.getAttribute("data-predict-dim") || "";
        b.setAttribute("aria-pressed", v === selectedChoice ? "true" : "false");
      });
    }

    choiceBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var val = btn.getAttribute("data-predict-winner") || btn.getAttribute("data-predict-dim") || "";
        applyChoice(val);
      });
    });

    if (slider && sliderOut) {
      slider.addEventListener("input", function () {
        sliderOut.textContent = Number(slider.value).toFixed(1) + " / 5";
      });
    }

    /* Restore existing prediction for this evaluation_id if present */
    if (evalId) {
      try {
        var rawSaved = sessionStorage.getItem(storageKey);
        if (rawSaved) {
          var parsed = JSON.parse(rawSaved);
          if (parsed.choice) applyChoice(parsed.choice);
          if (slider && sliderOut && typeof parsed.mean === "number") {
            slider.value = String(parsed.mean);
            sliderOut.textContent = parsed.mean.toFixed(1) + " / 5";
          }
          if (statusEl) statusEl.textContent = "Prediction locked — we'll compare it when the report loads.";
        }
      } catch (e) {}
    }

    if (saveBtn) {
      saveBtn.addEventListener("click", function () {
        var payload = {
          isAb: isAbDeck,
          choice: selectedChoice,
          mean: slider ? Number(slider.value) : null,
          savedAt: Date.now()
        };
        if (isAbDeck && !payload.choice) {
          if (statusEl) statusEl.textContent = "Pick Variant A, Variant B, or Split first.";
          return;
        }
        try {
          sessionStorage.setItem(storageKey, JSON.stringify(payload));
          if (evalId) sessionStorage.setItem("adtestpro.pred.latest", JSON.stringify(payload));
        } catch (e) {}
        if (statusEl) statusEl.textContent = "Prediction locked — we'll compare it when the report loads.";
      });
    }

    /* Inside the method carousel */
    var idxEl = deck.querySelector("[data-method-index]");
    var titleEl = deck.querySelector("[data-method-title]");
    var bodyEl = deck.querySelector("[data-method-body]");
    var dotsEl = deck.querySelector("[data-method-dots]");
    var prevBtn = deck.querySelector("[data-method-prev]");
    var nextBtn = deck.querySelector("[data-method-next]");
    var methodIdx = 0;

    function renderMethod(i) {
      methodIdx = (i + METHOD_NOTES.length) % METHOD_NOTES.length;
      var note = METHOD_NOTES[methodIdx];
      if (idxEl) idxEl.textContent = (methodIdx + 1) + " of " + METHOD_NOTES.length;
      if (titleEl) titleEl.textContent = note.title;
      if (bodyEl) bodyEl.textContent = note.body;
      if (dotsEl) {
        dotsEl.innerHTML = "";
        for (var d = 0; d < METHOD_NOTES.length; d++) {
          var dot = document.createElement("span");
          dot.className = "method-dot" + (d === methodIdx ? " is-current" : "");
          dotsEl.appendChild(dot);
        }
      }
    }

    if (prevBtn) prevBtn.addEventListener("click", function () { renderMethod(methodIdx - 1); });
    if (nextBtn) nextBtn.addEventListener("click", function () { renderMethod(methodIdx + 1); });
    deck.addEventListener("keydown", function (e) {
      var methodPane = deck.querySelector('[data-deck-pane="method"]');
      if (!methodPane || methodPane.hidden) return;
      if (e.key === "ArrowLeft") { e.preventDefault(); renderMethod(methodIdx - 1); }
      if (e.key === "ArrowRight") { e.preventDefault(); renderMethod(methodIdx + 1); }
    });
    renderMethod(0);
  });

  /* Live run status poller (replaces inline script in live.html) */
  var liveCard = document.getElementById("live");
  if (liveCard && liveCard.getAttribute("data-status-url")) {
    var statusUrl = liveCard.getAttribute("data-status-url");
    var liveStage = document.getElementById("live-stage");
    var liveBar = document.getElementById("live-bar");
    var liveElapsed = document.getElementById("live-elapsed");
    var livePanel = document.getElementById("live-panel");
    var liveLost = document.getElementById("live-lost");
    var liveFailed = document.getElementById("live-failed");
    var liveFailedMsg = document.getElementById("live-failed-msg");
    var lastStageLabel = "";

    updatePanelRoom(
      liveCard,
      liveCard.getAttribute("data-initial-stage") || "RECEIVED",
      parseInt(liveCard.getAttribute("data-personas-done") || "0", 10),
      parseInt(liveCard.getAttribute("data-personas-total") || "0", 10)
    );

    function renderLive(data) {
      if (data.state === "done" && data.redirect_url) {
        window.location.replace(data.redirect_url);
        return true;
      }
      if (data.state === "failed" && liveFailed && liveFailedMsg) {
        var msg = data.error || "Evaluation failed.";
        if (data.refunded) msg += " Your credits were automatically refunded.";
        liveFailedMsg.textContent = msg + " ";
        liveFailed.hidden = false;
        liveCard.classList.add("is-stopped");
        if (liveStage) liveStage.textContent = "Run failed";
        return true;
      }
      if (data.state !== "running") {
        if (liveLost) liveLost.hidden = false;
        liveCard.classList.add("is-stopped");
        if (liveStage) liveStage.textContent = "Run interrupted";
        return true;
      }
      if (data.stage_label && data.stage_label !== lastStageLabel) {
        lastStageLabel = data.stage_label;
        if (liveStage) liveStage.textContent = data.stage_label + "…";
      }
      if (liveBar && typeof data.percent === "number") liveBar.value = data.percent;
      if (liveElapsed) liveElapsed.textContent = data.elapsed_s + "s elapsed";
      if (livePanel && data.personas_total) {
        livePanel.textContent = data.personas_done + " of " + data.personas_total + " personas answered.";
      }
      updatePanelRoom(liveCard, data.stage || "RECEIVED", data.personas_done || 0, data.personas_total || 0);
      return false;
    }

    function pollLive() {
      fetch(statusUrl, { cache: "no-store", headers: { Accept: "application/json" } })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (data) {
          if (!data) {
            window.setTimeout(pollLive, 3000);
            return;
          }
          if (!renderLive(data)) window.setTimeout(pollLive, 1500);
        })
        .catch(function () { window.setTimeout(pollLive, 3000); });
    }
    pollLive();
  }

  /* Report prediction recap (only shown if user locked a pre-run prediction) */
  var recap = document.getElementById("prediction-recap");
  if (recap) {
    var rEvalId = recap.getAttribute("data-eval-id") || "";
    var rIsAb = recap.getAttribute("data-is-ab") === "1";
    var pred = null;
    try {
      var exact = rEvalId ? sessionStorage.getItem("adtestpro.pred." + rEvalId) : null;
      if (exact) {
        pred = JSON.parse(exact);
      } else {
        var latest = sessionStorage.getItem("adtestpro.pred.latest");
        if (latest) {
          var cand = JSON.parse(latest);
          if (cand && cand.isAb === rIsAb && Date.now() - (cand.savedAt || 0) < 10 * 60 * 1000) {
            pred = cand;
            if (rEvalId) sessionStorage.setItem("adtestpro.pred." + rEvalId, latest);
            sessionStorage.removeItem("adtestpro.pred.latest");
          }
        }
      }
    } catch (e) {}

    if (pred) {
      var text = "";
      if (rIsAb && pred.choice) {
        var actualW = recap.getAttribute("data-actual-winner") || "tie";
        var lblA = recap.getAttribute("data-label-a") || "Variant A";
        var lblB = recap.getAttribute("data-label-b") || "Variant B";
        var nameOf = function (w) { return w === "A" ? lblA : w === "B" ? lblB : "Split / Tie"; };
        var matched = pred.choice === actualW;
        text = "Your pre-run prediction: " + nameOf(pred.choice) +
          " · Panel result: " + nameOf(actualW) +
          (matched ? " (spot on!)" : " (panel disagreed — inspect the rationale below)");
      } else if (!rIsAb && (typeof pred.mean === "number" || pred.choice)) {
        var actualMean = recap.getAttribute("data-actual-mean") || "";
        var topDim = (recap.getAttribute("data-top-dim") || "").replace(/_/g, " ");
        var bits = [];
        if (typeof pred.mean === "number") bits.push("guessed mean " + pred.mean.toFixed(1) + "/5");
        if (pred.choice) bits.push("guessed top dimension " + pred.choice.replace(/_/g, " "));
        var actualBits = [];
        if (actualMean) actualBits.push("panel mean " + actualMean + "/5");
        if (topDim) actualBits.push("top dimension " + topDim);
        text = "Your pre-run prediction (" + bits.join(", ") + ") vs. actual (" + actualBits.join(", ") + ").";
      }
      if (text) {
        recap.textContent = text;
        recap.hidden = false;
      }
    }
  }

  /* A restored back/forward-cache page can show a stale form or pending state.
     Ask the server instead: while a run is active it redirects to the live view. */
  window.addEventListener("pageshow", function (e) {
    if (e.persisted && (document.getElementById("pending") ||
                        document.getElementById("live"))) {
      window.location.reload();
    }
  });
})();
