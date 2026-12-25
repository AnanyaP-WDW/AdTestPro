# Troubleshooting

Quick symptom → cause → fix reference for common local, Docker, and live-run issues.

## Setup & provider configuration

??? question "`install.sh` reports port `8000` is in use or cannot pull from GHCR"
    **Cause:** Another local service is bound to port `8000`, or the GHCR image tag is unavailable / offline.  
    **Fix:** Pass `--port <other_port>` (for example `--port 8080`) or `--build` to build the Docker image locally from source. See [Quickstart](../getting-started/quickstart.md#option-1-one-line-installer-recommended).

??? question "Navbar says `Not configured` even though `OPENAI_API_KEY` is in `.env`"
    **Cause:** By design, the Settings UI owns API keys exclusively and ignores environment `OPENAI_API_KEY`.  
    **Fix:** Click **`Not configured`** (or visit `/settings`), add a named key with your Base URL, activate it, and click **Test connection**.

??? question "`single-family pool` warning in Settings or report receipt"
    **Cause:** Only one model — or multiple models sharing one vendor prefix (e.g., all `openai/*`) — is selected in the scoring pool.  
    **Fix:** Check 2+ models from *different* vendors (e.g., `openai/gpt-4o-mini` + `anthropic/claude-sonnet-5` + `z-ai/glm-5.3-flash`) in **Settings → Scoring model pool**.

??? question "OS keychain toggle disabled or unavailable"
    **Cause:** Running inside Docker (`ADTESTPRO_DISABLE_KEYRING=1`) or headless Linux without a DBus session bus.  
    **Fix:** Expected behavior — keys are stored safely inside `settings.local.json` with `chmod 0600` inside your mounted `/data` volume.

??? question "PDF export button missing or `/runs/{id}/report.pdf` returns `503`"
    **Cause:** WeasyPrint or its native Pango/Cairo libraries aren't installed.  
    **Fix:** Use the Docker image (pre-installed), or install system libraries locally (`brew install pango` on macOS; `apt install libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8 fonts-dejavu-core` on Debian/Ubuntu).

## Running experiments

??? question "HTTP `409 Conflict` or redirected to `/runs/{id}/live?busy=1`"
    **Cause:** AdTestPro runs **one evaluation at a time** per process.  
    **Fix:** Wait for the active run to finish (it continues server-side even if you close the tab). Stale locks expire automatically after `ADTESTPRO_PIPELINE_TIMEOUT_S + 120s`.

??? question "A/B warning: `Low statistical power (n < 8)`"
    **Cause:** Panels smaller than 8 personas rarely reach statistical significance (`p < 0.05`) on exact Sign/Wilcoxon tests.  
    **Fix:** Use **12–25 personas** for reliable A/B significance testing.

??? question "A/B warning: `Position consistency is < 70%`"
    **Cause:** Personas switched picks when `(A, B)` order flipped to `(B, A)` — meaning the variants felt too close or the judge exhibited order bias.  
    **Fix:** Treat the result as **inconclusive** rather than picking a winner by raw score. Make a bolder differentiation between variants and re-test.

??? question "A/B warning: `Creative A and Creative B are identical files`"
    **Cause:** Both uploads share the exact same SHA-256 checksum.  
    **Fix:** Verify you uploaded two distinct files.

??? question "Cross-origin `403 Forbidden` when submitting behind a reverse proxy"
    **Cause:** Same-origin CSRF protection compares `Origin` against `Host`.  
    **Fix:** Ensure your proxy forwards the original `Host` header (see [Self-Hosting & Security](../getting-started/self-hosting-security.md#deploying-behind-a-reverse-proxy)) and configure `ALLOWED_ORIGINS`.

??? question "Probe drawer disabled or returns `422`"
    **Cause:** Either no provider key is configured (`503`), or you reached the **5-turn cap** (`MAX_PROBE_TURNS = 5`) for that persona session.  
    **Fix:** Check `/settings` if disabled, or edit and re-run a new evaluation to test a revised creative.
