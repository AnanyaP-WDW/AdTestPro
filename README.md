<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — synthetic testing for ad creatives" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>Synthetic testing for ad creatives — a fast, honest screening signal
  before you commission human research.</strong>
</p>

<p align="center">
  Screen ads, display banners, and design comps against a coverage panel of 1–25 AI personas,
  get deterministic evidence-linked scores on stable rubrics, and export a print-ready PDF report.
  Self-hosted, with your own provider keys.
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-1e4bc8" alt="License: GPLv3 or commercial"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"></a>
  <a href="#self-hosting"><img src="https://img.shields.io/badge/docker-ready-2496ed" alt="Docker ready"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="Built with FastAPI"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers"><img src="https://img.shields.io/github/stars/AnanyaP-WDW/AdTestPro?style=flat&color=1e4bc8" alt="GitHub stars"></a>
</p>

<p align="center">
  <a href="README.md"><strong>English</strong></a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://adtest.pro/"><strong>Website</strong></a> ·
  <a href="https://docs.adtest.pro/"><strong>Docs</strong></a> ·
  <a href="#see-it-in-action"><strong>See it in action</strong></a> ·
  <a href="#quickstart"><strong>Quickstart</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf"><strong>Sample report (PDF)</strong></a> ·
  <a href="#license"><strong>License</strong></a>
</p>

> **Honest label.** AdTestPro produces schema-valid, evidence-linked ad evaluations.
> It is an experimental creative-screening signal — not a replacement for human
> research — and it makes no CTR, sales, or causal-lift claims.

[See it in action](#see-it-in-action) · [Why AdTestPro?](#why-adtestpro) · [What you get](#what-you-get) · [How it works](#how-it-works) · [Quickstart](#quickstart) · [Configuration](#configuration) · [API](#api) · [Self-hosting & security](#self-hosting) · [Benchmarks & rigor](#benchmarks-rigor) · [Research](#research-grounding) · [Roadmap](#roadmap) · [Contributing](#contributing) · [License](#license)

<a id="see-it-in-action"></a>
## See it in action

Every run produces a decision-ready report — ranked dimension means (±1 SD), rating
distributions, a persona×dimension heatmap, profile radar, audience themes, concrete
recommendations, full observation/interpretation extraction, and one-click **PDF export**.

![AdTestPro evaluation report showing KPIs, ranked dimension scores, and recommended next actions](assets/screenshot-report.png)

Want to inspect complete, unedited 25-persona outputs before installing anything? Open a real PDF:
- **[Instantly — automated outreach (PDF, 25-persona panel)](examples/instantly-automated-outreach.pdf)**
- **[AI remodelling estimates (PDF, 25-persona panel)](examples/ai-remodelling-estimates.pdf)**

### Three-step screening workflow

| 1. Guided brief & creative preview | 2. Ten-rubric research setup | 3. Live progress (close-tab safe) |
|---|---|---|
| Upload an image ad, banner, or design comp with instant local preview, or click **Load sample brief** to try a ready-made brief in seconds. | Pick up to 5 dimensions from a bank of ten anchored 1–5 rubrics and choose a panel size from 1 to 25 personas. | Track live stages and answered personas while evaluations run server-side — closing or refreshing the tab never loses a run. |
| ![Guided brief with local image preview](assets/screenshot-brief.png) | ![Research setup with 10-rubric question bank and panel size](assets/screenshot-research-setup.png) | ![Live evaluation progress view](assets/screenshot-live.png) |

<a id="why-adtestpro"></a>
## Why AdTestPro instead of pasting an ad into ChatGPT?

Human research is the gold standard but takes weeks and costs thousands. Pasting an ad into
a chat window is instant, but produces sycophantic, uncalibrated feedback that shifts every
time you ask. AdTestPro sits in between:

| Failure mode in ad-hoc LLM prompts | How AdTestPro addresses it |
|---|---|
| **Model invents or smooths numbers** | Personas answer independently on anchored 1–5 rubrics; **pure Python computes and freezes** means, medians, SDs, distributions, and disagreement flags before synthesis runs. |
| **Single-vendor priors dominate** | Optional **multi-model debias hedge** (`ADTESTPRO_MODELS`) rotates personas across vendors (OpenAI, Anthropic, DeepSeek, Zhipu) and records per-call models in receipts. |
| **Hallucinated claims, logos, or prices** | Strict **observation vs. interpretation split**: visible text, claims, brand, and CTA require image-region quotes; missing elements stay `unknown`, never invented. |
| **Averaging hides strong objections** | Disagreement widens the range and triggers explicit flags; **minority themes survive synthesis by construction**. |
| **No audit trail or reproducibility** | Every run saves model IDs, prompt hashes, token counts, latency, repairs, and code revision to local SQLite (`adtestpro.db`) with one-click print-ready PDF export. |

Use AdTestPro to screen directions quickly and bring your strongest candidates to a human panel — not to replace that panel.

<a id="what-you-get"></a>
## What you get

| Capability | Details |
|---|---|
| **Flash-poll workflow** | Upload → define audience → score → iterate in 1–3 minutes. Supports **image ads**, **display banners** (judged at slot scale), and **design comps**. |
| **Synthetic A/B creative testing** | Compare Creative A vs. Creative B on the **exact same coverage panel** (`/ab` or `POST /api/ab-tests`) with paired-model vendor debiasing, blinded dual-pass position-swap choice (`Option 1`/`Option 2`), exact non-parametric stats (Sign test, Wilcoxon DP, Holm-Bonferroni, paired bootstrap 95% CI), segment split breakdowns, and A/B persona probing. |
| **Coverage panel, not fake people** | 1–25 personas (default 12) spanning your pain points, interests, familiarity, price sensitivity, and skeptical→receptive stance — each with concrete situation, job-to-be-done, current alternative, objections, proof needs, and switching cost. Every fact traces to `supplied` vs. `inferred (hypothesis + basis)`. No fake names, no sensitive attributes. |
| **Stable 1–5 rubrics** | Bank of ten anchored rubrics: *attention, clarity, relevance, credibility, action intent, brand salience, distinctiveness, emotional response, memorability, information sufficiency* (pick up to 5 per run). |
| **Multi-model debias hedge** | Rotate models across personas during scoring (`ADTESTPRO_MODELS`) plus a dedicated vision model (`ADTESTPRO_IMAGE_MODEL`) for image extraction. |
| **Self-hosted keys & providers** | Manage multiple named provider keys in **Settings** (OpenRouter default, OpenAI direct, or local OpenAI-compatible endpoints like Ollama). Stored in gitignored `settings.local.json` (mode `0600`) or your OS keychain. |
| **Visual report + PDF export** | Ranked dimension means (±1 SD), distributions, persona×dimension heatmap, profile radar, panel composition, theme sentiment, model mix, and evidence confidence — all pure HTML/CSS so the PDF matches the web report verbatim. |
| **Zero-CDN operator UI** | Light/dark themes, keyboard-accessible, local preview, remembered form inputs, one-click **Load sample brief**, no external fonts or CDN trackers. |

<a id="how-it-works"></a>
## How it works — Flash Poll pipeline

```mermaid
flowchart TD
    A0{"Settings · provider ready?<br/>(active key + Base URL)"}
    A0 -->|"no"| S0["Settings page<br/>(add / edit / activate key)"]
    S0 --> A0
    A0 -->|"yes"| A["Brief + creative<br/>(form / API)"]
    A --> B{"P1 · validate<br/>(pure Python)"}
    B -->|"parse_brief, select_questions,<br/>verify_creative"| C["P3 · build_coverage_matrix<br/>(pure Python)"]
    C --> D["P3 · generate_personas<br/>LLM: personas + repair"]
    D --> E{"P4 · validate_personas_deterministic<br/>(pure Python)"}
    E -->|"fail"| D
    E -->|"pass"| F["_llm_consistency_check<br/>LLM: consistency (advisory)"]
    F --> G["E3 · extract_ad<br/>LLM: extraction (image model)"]
    G --> H["S2 · collect_responses<br/>LLM: respond × N personas (parallel)"]
    H --> I{"S3 · aggregate<br/>(pure Python)"}
    I --> J["S4 · synthesize<br/>LLM: synthesize + repair"]
    J --> K["S5 · critic<br/>LLM: critic (audit only)"]
    K --> M["runs_store.record<br/>(SQLite + thumbnail)"]
    M --> L["Report + PDF + receipts<br/>(scores frozen before J)"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef ui fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class A0,S0 ui;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
```

Blue stages are bounded LLM calls (at most 3 provider calls per stage, including format fallback and one schema repair); green stages are pure Python; purple stages are the Settings provider gate. Aggregation freezes all scores before synthesis and the critic run — models can contextualize numbers but never alter them.

<a id="quickstart"></a>
## Quickstart

### Option 1: One-line installer (recommended)

Requires Docker + Docker Compose v2. Pulls the prebuilt multi-arch GHCR image (`amd64` / `arm64`), writes `~/.adtestpro/compose.yml` with the persistent `adtestpro-data:/data` volume, binds `127.0.0.1:8000` by default, and waits for `/health`:

```bash
curl -fsSL https://adtest.pro/install.sh | bash
```

Inspect [`scripts/install.sh`](scripts/install.sh) before running — plain readable bash (`set -euo pipefail`), zero obfuscation. Common flags:

```bash
# Bind on LAN / server (auto-generates a 256-bit ADTESTPRO_AUTH_TOKEN in ~/.adtestpro/.env)
curl -fsSL https://adtest.pro/install.sh | bash -s -- --bind 0.0.0.0 --port 8080

# Build locally from source instead of pulling from GHCR
curl -fsSL https://adtest.pro/install.sh | bash -s -- --build

# Update in place (preserves settings, auth token, and /data)
curl -fsSL https://adtest.pro/install.sh | bash -s -- --update

# Uninstall (prompts before deleting adtestpro-data)
curl -fsSL https://adtest.pro/install.sh | bash -s -- --uninstall
```

### Option 2: Docker Compose from source

Includes WeasyPrint PDF system libraries automatically and persists your settings and run history in the `adtestpro-data` volume:

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
docker compose up --build
```

*(For local development with hot reload, run `make dev` instead.)*

### Option 3: Local Python (`venv`)

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

*(Local PDF export via WeasyPrint requires Pango/Cairo — on macOS run `brew install pango`; on Debian/Ubuntu install `libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8`. Without them the app still runs cleanly and hides the PDF button.)*

### Configure & run your first evaluation

1. Open `http://localhost:8000/settings`, add your provider API key, and click **Test connection**.
   - Blank Base URL resolves to **OpenRouter** (`https://openrouter.ai/api/v1`).
   - Built-in presets also cover **OpenAI** (`https://api.openai.com/v1`) and local **Ollama** (`http://localhost:11434/v1`).
   - Keys are saved in gitignored `settings.local.json` (mode `0600`); `.env` keys are never read by the web app.
2. Open `http://localhost:8000/`, upload a PNG/JPEG (≤15 MB), fill the brief (or click **Load sample brief**), pick up to 5 rubrics, and click **Run evaluation**.
3. Check liveness/readiness anytime: `GET /health` (`{"status": "healthy"}`) and `GET /ready` (`{"ready": true, ...}`).

<a id="configuration"></a>
## Configuration

| Variable | Required | Default | Purpose |
|---|---|---|---|
| Provider key | via UI | — | Managed in **Settings → Provider**; stored in `settings.local.json` (`0600`) or OS keychain, never read from `.env` |
| Base URL | via UI | OpenRouter | Per-key in **Settings → Provider**; blank resolves to `https://openrouter.ai/api/v1` |
| `ADTESTPRO_AUTH_TOKEN` | no | — | Shared secret for HTTP Basic (browser) and `Authorization: Bearer` (API). Leave blank for loopback-only local use; **set before exposing beyond localhost** |
| `ADTESTPRO_MODEL` | no | `openai/gpt-4o-mini` | Primary model ID (vision-capable for extraction). Configurable in **Settings → Models** or via env |
| `ADTESTPRO_MODELS` | no | — | Comma-separated scoring pool rotated across personas (debias hedge). Configurable in **Settings → Models** or via env |
| `ADTESTPRO_IMAGE_MODEL` | no | primary model | Dedicated vision model for the single image-extraction call |
| `ADTESTPRO_MAX_CONCURRENCY` | no | `4` | Max concurrent provider calls |
| `ADTESTPRO_TIMEOUT_S` | no | `60` | Per-call timeout in seconds (set `120+` for ~6k-token structured outputs) |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | no | `300` | Whole-run wall-clock budget in seconds |
| `ALLOWED_ORIGINS` | no | `http://localhost:8000,…` | Comma-separated CORS allowlist |
| `ADTESTPRO_LOG_LEVEL` | no | `INFO` | Terminal log level |
| `ADTESTPRO_DATA_DIR` | no | repo root | Directory for `settings.local.json`, `preferences.json`, and `adtestpro.db` (Docker sets `/data`) |
| `ADTESTPRO_DISABLE_KEYRING` | no | — | Set to `1` to skip OS keychain probing (headless/Docker/CI) |
| `ADTESTPRO_REVISION` | no | — | Code revision stamped into receipts when git is unavailable (containers) |
| `ADTESTPRO_HIDE_WATERMARK` | no | — | Set to `1` to remove the faint diagonal `AdTestPro · adtest.pro` watermark from exported PDF reports (commercial / white-label opt-out) |
| `OPENAI_API_KEY` | no | — | Used only by `benchmarks/evaluate.py` CLI live runs |

<a id="api"></a>
## API

```bash
curl -X POST http://localhost:8000/api/evaluations \
  -F product_description="Reusable insulated water bottle" \
  -F campaign_objective="Test launch creative" \
  -F age_min=25 -F age_max=40 \
  -F location="Austin, Texas, USA" \
  -F interests="running, coffee" \
  -F pain_points="lack of time, plastic waste" \
  -F category_familiarity=casual \
  -F question_ids=attention,clarity,relevance \
  -F persona_count=12 \
  -F image=@ad.png
```

Returns a single `EvaluationResult` JSON payload (`status`, `brief`, `personas`, `extraction`,
`responses`, `scores.per_question`, `themes`, `recommendations`, `uncertainty`, and `trace`).
Send an optional `X-Idempotency-Key` header for safe replays. Interactive OpenAPI docs live at `/docs`.

To run a within-subject **Synthetic A/B test** via API, post `image_a` and `image_b` to `POST /api/ab-tests` (supports `label_a`, `label_b`, `swap_debias=true|false`, and `X-Idempotency-Key`), returning `ABTestResult` with exact Sign test, Wilcoxon, Holm-Bonferroni, and paired bootstrap CIs.

Typical cost: **~$0.05–0.15** for a 12-persona × 3-question run on `openai/gpt-4o-mini`, scaling with panel size and question count.

<a id="self-hosting"></a>
## Self-hosting &amp; security

### Docker Compose

```bash
# Build and run in foreground (Ctrl-C to stop)
docker compose up --build

# Or run detached
docker compose up --build -d

# Follow logs / stop (preserves settings and history in volume adtestpro-data)
docker compose logs -f
docker compose down
```

### Plain Docker (or prebuilt GHCR image on tagged releases)

```bash
docker build -t adtestpro .
docker run -d --name adtestpro \
  -p 127.0.0.1:8000:8000 \
  -v adtestpro-data:/data \
  -e ADTESTPRO_DATA_DIR=/data \
  --restart unless-stopped \
  adtestpro
```

### Security boundaries

- **Loopback by default**: `docker-compose.yml` and [`scripts/install.sh`](scripts/install.sh) bind `127.0.0.1:8000:8000` so local setups aren't accidentally exposed to your LAN.
- **Shared-token authentication**: Set `ADTESTPRO_AUTH_TOKEN` before exposing AdTestPro beyond localhost (e.g., behind a reverse proxy or on a team server); `scripts/install.sh` auto-generates a 256-bit token in `~/.adtestpro/.env` (`0600`) whenever you pass a non-localhost `--bind`. All routes except `/health` require HTTP Basic (password = token) or `Authorization: Bearer <token>`.
- **CSRF & security headers**: State-changing requests enforce same-origin checks (`Origin`/`Host` and `Sec-Fetch-Site`), strict CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, and `Cache-Control: no-store`. Preserve the original `Host` header behind reverse proxies.
- **Single-user, one-run-at-a-time**: Settings and SQLite history (`adtestpro.db` in `ADTESTPRO_DATA_DIR`) are server-global; concurrent submissions redirect to `/runs/{id}/live` (browser) or return `409` (API).
- **No secret or creative leaks**: Keys live in `settings.local.json` (`0600`) or the OS keychain and are never logged. Run logs carry IDs, stage timings, token counts, and estimated cost only. See [SECURITY.md](SECURITY.md) for vulnerability reporting.

<a id="benchmarks-rigor"></a>
## Benchmarks &amp; rigor

- [`benchmarks/README.md`](benchmarks/README.md) — PersonaBench / AdExtract-60 / AdScore-24 protocols, gate thresholds, and what remains blocked on human data
- [`benchmarks/evaluate.py`](benchmarks/evaluate.py) — metrics, bit-identical cached replay (`replay-cached`), live stability (`replay-fresh`), and generic-vs-specific persona ablation (`specificity`)
- **292 offline tests** (`python -m pytest tests/ -q`) exercise the Flash Poll & A/B pipelines, exact statistical engine, API, security boundary, report views, persona probe, PDF export, and self-host installer with zero network access

<a id="research-grounding"></a>
## Research grounding

**Persona specificity.** Personas are made *decision-relevant* — concrete situation,
objections, proof needs, switching cost — rather than decorative. Agents grounded in rich
self-reports reach 82–86% of participants' own test–retest consistency vs. **74% for
demographics-only**, with diminishing returns once sufficient in-domain evidence is present
(Park et al., 2024); conditioning on detailed socio-demographic context reproduces human
subgroup response distributions while ungrounded trivia amplifies stereotypes (Argyle et al.,
2022/23). Specificity therefore acts as a **brief-grounded differentiation mechanism**, not a
claim of population representativeness.

<details>
<summary><strong>Academic references (most-cited first)</strong></summary>

1. Generative Agents (Park et al., Stanford/Google, UIST'23) — <https://arxiv.org/abs/2304.03442>
2. Out of One, Many / Silicon Samples (Argyle et al., 2022/23) — <https://arxiv.org/abs/2209.06899>
3. Automatic Understanding of Image/Video Ads (Hussain et al., CVPR'17) — <https://people.cs.pitt.edu/~kovashka/ads/>
4. Generative Agent Simulations of 1,000 People (Stanford, 2024) — <https://arxiv.org/abs/2411.10109>
5. Persuasion Strategies in Ads (AAAI'23) — <https://doi.org/10.1609/aaai.v37i1.25076>
6. Focus Agent: LLM Virtual Focus Group (2024) — <https://arxiv.org/html/2409.01907>
7. ADVI-SOR (ACL Industry'26) — <https://aclanthology.org/2026.acl-industry.28.pdf>
8. TRADE (ACL'24) — <https://aclanthology.org/2024.acl-short.77.pdf>
9. SimAB: Persona-Conditioned Synthetic A/B Testing (Rieder et al., ETH Zurich & Adobe Research)
10. Judging LLM-as-a-Judge / Position-Swap Debiasing (Zheng et al., NeurIPS'23; Wang et al., ACL'23/24)
11. Pairwise or Pointwise? Hybrid Evaluation Robustness (Tripathi et al., COLM'25)

</details>

<details>
<summary><strong>Industry &amp; open-source context</strong></summary>

9. Microsoft TinyTroupe — <https://github.com/microsoft/TinyTroupe>
10. I Asked 100 AI Agents to Judge an Ad (Every.to, 2025) — <https://every.to/also-true-for-humans/how-i-made-ai-think-like-a-focus-group>
11. Evidenza / Toluna Instant / SyntheticUsers — <https://www.evidenza.ai/>
12. your-ai-focus-group — <https://github.com/shagghiesuperstar/your-ai-focus-group>

</details>

<a id="roadmap"></a>
## Roadmap

| Capability | Status |
|---|---|
| Coverage panel, extraction, 10-rubric scoring, synthesis, critic | **Shipped** |
| Static creatives: image ad, display banner (slot-scale), design comp | **Shipped** |
| User-defined panel size (1–25) & multi-model debias hedge | **Shipped** |
| Saved runs, live progress view, print-ready PDF export | **Shipped** |
| Side-by-side A/B creative comparison (within-subject + exact stats) | **Shipped** |
| GIF / short video (sampled frames, visual-only) | Planned |
| Headless flash-poll endpoint (`POST /api/flash`) | Planned — lightweight CI/CD and ad-builder integration |
| Human-panel calibration for benchmark gates | **Blocked on human data** |

<a id="contributing"></a>
## Contributing

Issues, bug reports, and pull requests are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for local setup, offline test commands, and PR guidelines, [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for community standards, and [CHANGELOG.md](CHANGELOG.md) for release history.

Keep the project's honest-label tone: no inflated claims, and every new behavior ships with offline tests.

<a id="license"></a>
## License

AdTestPro is **dual-licensed**:

- **Open source** — [GNU GPLv3](LICENSE). Free to use, modify, and self-host if your distributed derivative work is also released under a GPLv3-compatible license.
- **Commercial** — required for proprietary products, closed-source commercial derivatives, or distributions without GPLv3 source-disclosure requirements. See [COMMERCIAL_LICENSE.md](COMMERCIAL_LICENSE.md), visit <https://adtest.pro/license>, or contact <support@adtestpro.com>.

<a id="cta"></a>
## Start screening in minutes, not weeks

Run the one-line installer (`curl -fsSL https://adtest.pro/install.sh | bash`), add a provider key in **Settings**, and test your next creative against a synthetic audience — before committing to a human panel.

<p align="center">
  <a href="#quickstart"><strong>Get started →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">Read a sample report</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">Star on GitHub</a>
</p>

Copyright (c) 2026 Ananya Pathak. All rights reserved.
