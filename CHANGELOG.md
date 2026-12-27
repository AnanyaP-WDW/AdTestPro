# Changelog

All notable changes to AdTestPro are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **PDF report diagonal watermark with commercial opt-out**: faint, unclipped diagonal `AdTestPro · adtest.pro` vector SVG watermark on every page of exported Flash Poll (`report_pdf.html`) and Synthetic A/B Test (`ab_report_pdf.html`) PDFs layered cleanly behind all charts, tables, and tabular numbers, with `ADTESTPRO_HIDE_WATERMARK=1` opt-out for commercial/white-label deployments.
- **One-line self-host installer (`scripts/install.sh`)**: transparent, `shellcheck`-clean bash installer (`curl -fsSL https://adtest.pro/install.sh | bash`) with prerequisite & port checks, prebuilt multi-arch GHCR image pull (`--build` local fallback), `~/.adtestpro/compose.yml` + `0600` `.env` generation with persistent `adtestpro-data:/data`, loopback default (`127.0.0.1:8000`) with automatic 256-bit `ADTESTPRO_AUTH_TOKEN` generation for non-localhost binds, `/health` readiness wait, idempotent `--update`, confirmation-gated `--uninstall`, 16 offline installer tests (`tests/test_install_script.py`), and CI ShellCheck lint gate.
- **Documentation site (`docs/`, MkDocs Material at `https://docs.adtest.pro/`)**: searchable light/dark docs site with self-hosted Inter & JetBrains Mono WOFF2 fonts (zero CDN), cohesive `https://adtest.pro/` navigation/footer links, open-core Self-Hosted / Commercial / Cloud (Waitlist) cards, visible Changelog & Releases page, complete verbatim tooltips & 10-rubric 1–5 anchor glossary, statistical engine deep dive, REST API & env var reference, annotated scientific bibliography, dark-mode app screenshots, automated drift-guard tests (`tests/test_docs.py`), and strict CI build check (`.github/workflows/docs.yml`).
- **Synthetic A/B Creative Testing** (`/ab`, `POST /ab/evaluate`, `POST /api/ab-tests`): literature-grounded within-subject paired comparison reusing AdTestPro's shared coverage panel, dual extraction, and paired-model round-robin vendor debiasing (`pool[i % len(pool)]` constant per persona across A, B, and pairwise passes).
- **Pure-Python Statistical Validation Engine** (`app/core/stats.py`, zero `scipy`/`numpy`): exact two-sided Binomial Sign test, Wilson 95% CI, exact subset-sum DP Wilcoxon signed-rank test with rank-biserial effect size `r`, Holm-Bonferroni FWER correction, deterministic seeded paired bootstrap 95% CIs, dual-pass position-swap debiasing (`Option 1`/`Option 2` blinding with `position_consistency_rate`), and deterministic screening verdict tiers (`clear_leader`, `directional_lean`, `inconclusive`).
- **A/B Report, Diverging Delta SVG, PDF Parity & A/B Persona Probe**: side-by-side creative cards, 4 KPI cards with plain-English tooltips, diverging paired-delta SVG with 95% bootstrap CI whiskers (`ab_delta_svg`), Buyer Segment Split Breakdown, comparative synthesis (*Why winner won*, *What runner-up did better — steal for Variant C*, *Segment notes*, *Next actions*), WeasyPrint PDF export, backward-compatible SQLite migration (`run_type`, `thumb_uri_b`), bundled challenger sample creative (`app/static/sample-ad-b.jpg`), and A/B-aware Bounded Persona Probe (`probe_ab.txt`).
- Plain-English end-user tooltips for every report heading, metric parameter, and Bounded Diagnostic Probe control (Web-only, omitted in PDF).
- Monotone-cubic SVG frequency distribution curve graphs (`1 → 5` with shaded area, point counts, dashed mean line, and amber polarization highlight) in Visual summary → Distribution on Web and PDF.
- Collapsible/expandable `<details>` run warnings banner (collapsed by default on Web, expanded in PDF).
- **Buyer-fit & friction diagnostics** on Web and PDF reports: deterministic buyer-slice scoring (by stance, price sensitivity, brief pain points, interests, and familiarity), directional readout, missing creative essentials (`unknown`) + NEI leak summary, and recurring buyer objections/proof gaps.
- **Bounded Diagnostic Persona Probe** (`POST /api/runs/{evaluation_id}/probe` + slide-over drawer): interrogate any persona from a completed run with anti-sycophancy grounding, frozen original scores, verified evidence links, 4 one-click diagnostic prompts, and a 5-turn cap.
- Decision-relevant persona specifics (`situation`, `job_to_be_done`, `current_solution`, `objections`, `proof_needs`, `switching_cost`) rendered in Coverage panel profiles on both Web and PDF.
- Pure-vector geometric logo (`assets/logo.svg` & `app/static/logo.svg`), browser favicon, redesigned light/dark README banners, and `1280x640` GitHub social preview card.
- One-click **Load sample brief** button on the evaluation form for fast first-run testing.
- Ollama (`http://localhost:11434/v1`) Base URL preset in Settings.
- Open-source community files (`COMMERCIAL_LICENSE.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `pyproject.toml`, issue/PR templates, Dependabot config).
- Multi-version Python (`3.11`, `3.12`) + Docker build verification in CI and GHCR release workflow (`.github/workflows/docker.yml`).

### Changed
- Restored `LICENSE` to verbatim GNU GPLv3 for automatic license detection; moved commercial licensing details to `COMMERCIAL_LICENSE.md`.
- Made the `Not configured` status badge in the navbar a clickable link to `/settings`.
- Clarified keychain status hint in Settings when running inside headless/container environments (`ADTESTPRO_DISABLE_KEYRING=1`).
- Tightened `Dockerfile` / `.dockerignore` to copy only `assets/logo.svg` into runtime images.

### Fixed
- Fresh evaluation reports now respect `engine_available()` before showing the PDF download button.
- Settings **Test connection** now probes the model currently entered in the form instead of the previously saved model.
- Aligned `ADTESTPRO_AUTH_TOKEN` and `adtestpro.db` documentation across `README.md`, translated READMEs, and `runs.html`.

## [2.0.0] - 2026-12-03

### Added
- Complete v2 Flash-Poll pipeline: brief & creative validation, coverage-matrix persona generation (1–25 personas with decision-relevant specificity), observation-vs-interpretation ad extraction, 10-rubric bank (up to 5 per run), deterministic Python score aggregation, synthesis, and critic audit.
- Support for static image ads, display banners (slot-scale), and design comps.
- Multi-model debias hedge (`ADTESTPRO_MODELS`) and dedicated vision model option (`ADTESTPRO_IMAGE_MODEL`).
- Settings UI with multi-key management (add, edit, activate, reveal, delete), per-key Base URL, optional OS keychain storage, and live connection probe.
- Local SQLite run history (`/runs`), live progress tracking (`/runs/{id}/live`), one-active-run guard, and print-ready WeasyPrint PDF reports (`/runs/{id}/report.pdf`).
- Network security boundary (`ADTESTPRO_AUTH_TOKEN`, same-origin CSRF checks, CSP, and security headers).
- Docker Compose production & hot-reload dev workflows (`Makefile`, `docker-compose.dev.yml`) and multi-language READMEs (`en`, `es-ES`, `pt-BR`, `de`, `zh-CN`).
