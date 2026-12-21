# Architecture & Benchmarks

## Codebase map

```text
app/
├── main.py                  # FastAPI app, middleware (security/CORS), /health, /ready, /docs
├── security.py              # Optional token auth, CSRF same-origin, CSP headers
├── core/
│   ├── models.py            # Pydantic v2 contracts, PROMPT_VERSIONS, MAX_* constants
│   ├── pipeline.py          # Flash Poll pipeline + 10-rubric QUESTIONS bank + coverage matrix
│   ├── ab_pipeline.py       # Within-subject A/B pipeline + position-swap pairwise judge
│   ├── stats.py             # Pure-Python exact statistics (zero scipy/numpy)
│   ├── probe.py             # Bounded anti-sycophancy probe (Flash Poll + A/B)
│   ├── llm.py               # Bounded async OpenAI-compatible client (MAX_LLM_CALLS = 3)
│   ├── media.py             # Creative boundary check (MIME, 15 MB, 40 MP, IAB banner sizes)
│   ├── active.py            # One-run-at-a-time registry + live progress bands
│   ├── runs.py              # SQLite WAL store + backward-compatible _migrate()
│   ├── settings.py          # Multi-key Settings store + optional OS keychain
│   ├── prefs.py             # Remembered form inputs (never stores creatives)
│   └── prompts/             # Versioned prompt templates (SHA-256 hashed per trace)
├── report/
│   ├── view.py              # Pure-Python Flash Poll view model + QUESTION_TOOLTIPS
│   ├── ab_view.py           # Pure-Python A/B view model + AB_STAT_TOOLTIPS
│   ├── charts.py            # Self-contained SVG data URIs (radar, distribution, ab_delta)
│   └── pdf.py               # WeasyPrint HTML → PDF renderer (no external base URL)
├── routers/
│   ├── pages.py             # HTML routes + PDF route
│   └── evaluations.py       # JSON API routes (/api/evaluations, /api/ab-tests, /probe)
├── templates/               # Jinja2 templates + shared Web/PDF partials
└── static/                  # app.css, app.js, logo.svg, sample-ad.jpg, sample-ad-b.jpg
```

## Core engineering invariants

| Invariant | How it is enforced |
|---|---|
| **Frozen deterministic math** | `scores` (Flash Poll) and `stats` / `scores_a` / `scores_b` (A/B) are JSON-serialized before synthesis/critic run and asserted bit-identical afterward. |
| **Bounded LLM calls** | `MAX_LLM_CALLS = 3` per structured call (initial + format downshift + single schema repair); `ADTESTPRO_MAX_CONCURRENCY` semaphore; `ADTESTPRO_PIPELINE_TIMEOUT_S` wall-clock ceiling. |
| **Prompt-injection fencing** | Untrusted brief text, ad extractions, and probe inputs are wrapped inside `untrusted_block(...)` XML fences. |
| **Prompt provenance** | Every run stamps `PROMPT_VERSIONS`, 16-char SHA-256 `prompt_hashes`, `pipeline_version`, `schema_version`, and git `code_revision` into its trace. |
| **Zero-CDN app UI** | App HTML/CSS contains zero external fonts, trackers, or CDN scripts (only `/docs` and `/redoc` receive scoped `DOCS_CSP`). |
| **Web ↔ PDF parity** | Web and PDF render the exact same partial template (`_report_sections.html` / `_ab_report_sections.html`) from the exact same view dict. |

## SQLite schema (`adtestpro.db`)

Single `runs` table (WAL mode, `chmod 0600`). Older databases automatically gain new columns via `_migrate()` without data loss:

```sql
CREATE TABLE IF NOT EXISTS runs (
  evaluation_id     TEXT PRIMARY KEY,
  created_at        TEXT NOT NULL,
  status            TEXT NOT NULL,
  run_type          TEXT NOT NULL DEFAULT 'flash_poll',
  panel_size        INTEGER NOT NULL,
  question_ids      TEXT NOT NULL,
  overall_mean      REAL,
  valid_responses   INTEGER NOT NULL,
  missing_responses INTEGER NOT NULL,
  model             TEXT NOT NULL,
  thumb_uri         TEXT,
  thumb_uri_b       TEXT,
  summary           TEXT,
  result_json       TEXT NOT NULL
);
```

- Flash Poll IDs: `eval-<12 hex>` (`run_type = 'flash_poll'`, `overall_mean` = unweighted mean).
- A/B Test IDs: `ab-<12 hex>` (`run_type = 'ab_test'`, `overall_mean` = `composite_delta`).

## Prompt versions (`PROMPT_VERSIONS`)

| Stage | Version string |
|---|---|
| `personas` | `personas-v5` |
| `extract_ad` | `extract_ad-v2` |
| `extract_banner` | `extract_banner-v1` |
| `extract_design` | `extract_design-v1` |
| `respond` | `respond-v4` |
| `synthesize` | `synthesize-v1` |
| `consistency` | `consistency-v2` |
| `critic` | `critic-v1` |
| `probe` | `probe-v1` |
| `pairwise` | `pairwise-v1` |
| `synthesize_ab` | `synthesize_ab-v1` |
| `probe_ab` | `probe_ab-v1` |

## Benchmarks & calibration status

Engineering tooling lives in [`benchmarks/evaluate.py`](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/benchmarks/evaluate.py) (stdlib only):

```bash
# Deterministic bit-identical cached replay (runs in CI)
venv/bin/python benchmarks/evaluate.py replay-cached

# Score predictions against human panel ratings
venv/bin/python benchmarks/evaluate.py metrics --pred preds.json --human humans.json

# Fresh live stability check & generic-vs-specific persona ablation (needs API key)
venv/bin/python benchmarks/evaluate.py replay-fresh --n 5
venv/bin/python benchmarks/evaluate.py specificity \
  --brief brief.json --image ad.png --questions clarity,relevance --panel 12
```

### What remains blocked on human data

| Benchmark | Status | Gate summary |
|---|---|---|
| **P5 PersonaBench-MVP** | Blocked on ~30 consenting participants | Profile fidelity ≥95%, contradiction ≤5%, variance ratio 0.70–1.30 |
| **E5 AdExtract-60** | Blocked on 60 ads + 2 independent annotators | κ ≥ 0.60, core micro-F1 ≥ 0.90, persuasion macro-F1 ≥ 0.65, unsupported <3% |
| **S6 AdScore-24** | Blocked on 24 ads × ~15 human ratings | Spearman ≥ 0.50, MAE ≤ 0.75, pair accuracy ≥ 70%, fresh-run SD ≤ 0.20 |
| **V1 Holdout** | Blocked until above pass | 12 unseen ads (`holdout_manifest.json`), run once |

Until those gates pass with real human panels, AdTestPro maintains its honest label: *"Produces schema-valid, evidence-linked ad evaluations."*
