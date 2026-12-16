# Contributing to AdTestPro

Thanks for considering a contribution to AdTestPro. Issues, bug reports, documentation fixes, and pull requests are all welcome.

## Guiding principles

1. **Keep the honest-label tone.** AdTestPro is a creative-screening signal, not a replacement for human research. Never add inflated claims about CTR, ROAS, sales lift, or population representativeness.
2. **Scores stay deterministic.** Every numeric aggregate (means, medians, standard deviations, distributions, disagreement flags) is computed in pure Python before synthesis or critic stages run. LLMs never write or alter aggregate scores.
3. **Every behavior ships with offline tests.** New pipeline, API, report, or UI behavior must be covered by fast offline tests using `tests/fake_client.py` (zero network calls).
4. **Zero remote runtime dependencies.** The web UI ships with zero CDN scripts, external fonts, or third-party trackers. Keep it self-contained.

## Local development setup

### Option A — Docker Compose with hot reload (recommended)

```bash
make dev
```

This builds the image, mounts the repository at `/app`, and runs `uvicorn` with `--reload` scoped to `app/`. Run `make dev-down` to stop (settings and run history stay in the `adtestpro-data` volume).

### Option B — Local Python virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

For local PDF export via WeasyPrint, install Pango/Cairo:
- **macOS**: `brew install pango`
- **Debian / Ubuntu**: `sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8`

## Running tests & checks

Run these before opening a PR:

```bash
# Full offline test suite (zero network, fake LLM client)
python -m pytest tests/ -q

# Bytecode compilation check
python -m compileall -q app/

# Deterministic cached benchmark replay
python benchmarks/evaluate.py replay-cached
```

## Project map

- `app/main.py` — FastAPI app assembly, middleware wiring, `/health` and `/ready`
- `app/security.py` — optional shared-token auth (`ADTESTPRO_AUTH_TOKEN`), CSRF same-origin enforcement, security headers
- `app/core/` — schemas (`models.py`), LLM adapter (`llm.py`), pipeline stages (`pipeline.py`), settings/keychain (`settings.py`), SQLite run store (`runs.py`), active-run slot (`active.py`)
- `app/routers/` — JSON API (`evaluations.py`) and browser pages (`pages.py`)
- `app/report/` — view model (`view.py`), HTML/CSS charts (`charts.py`), WeasyPrint PDF renderer (`pdf.py`)
- `app/templates/` & `app/static/` — Jinja templates, design-token CSS, vanilla JS
- `benchmarks/` — metric scripts, deterministic replay, and specificity ablation
- `tests/` — offline pytest suite and JSON fixtures

## Pull request process

1. Fork the repository and branch from `main`.
2. Keep PRs focused and small where possible.
3. Never commit secrets (`.env`, `settings.local.json`, API keys) or local SQLite databases (`adtestpro.db`).
4. Ensure `pytest tests/ -q`, `python -m compileall -q app/`, and `benchmarks/evaluate.py replay-cached` all pass.
5. Update `README.md` (and `CHANGELOG.md` when appropriate) if you change user-facing behavior or configuration.

## Licensing

AdTestPro is dual-licensed under **GNU GPLv3** ([LICENSE](LICENSE)) and a **Commercial License** ([COMMERCIAL_LICENSE.md](COMMERCIAL_LICENSE.md)). By submitting a contribution, you agree that your contribution may be distributed under both licenses.
