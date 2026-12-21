# REST API & Routes

Interactive OpenAPI / Swagger UI documentation is served live at **`/docs`** (and ReDoc at **`/redoc`**).

If `ADTESTPRO_AUTH_TOKEN` is set, include **`Authorization: Bearer <token>`** (or HTTP Basic with password = token) on every request except `/health`.

---

## API Endpoints

### `POST /api/evaluations`

Run a single-creative **Flash Poll** evaluation and return an `EvaluationResult` JSON payload.

**Content type:** `multipart/form-data`

| Field | Type | Required | Notes |
|---|---|---|---|
| `image` | file | Yes | PNG or JPEG, max 15 MB / 40 MP |
| `product_description` | string | Yes | 1–2000 chars |
| `campaign_objective` | string | Yes | 1–1000 chars |
| `age_min`, `age_max` | int | Yes | 13–100, `age_min ≤ age_max` |
| `location` | string | Yes | 1–200 chars |
| `interests` | string | Yes | Comma-separated |
| `pain_points` | string | Yes | Comma-separated |
| `category_familiarity` | string | No | `new` \| `casual` *(default)* \| `regular` \| `expert` |
| `gender_constraint` | string | No | Optional constraint |
| `price_sensitivity` | string | No | `low` \| `medium` \| `high` |
| `brand_familiarity` | string | No | `unaware` \| `aware` \| `customer` \| `loyal` |
| `question_ids` | string | No | Comma-separated (1–5 ids; default `attention,clarity,relevance`) |
| `persona_count` | int | No | 1–25 (default `12`) |
| `creative_kind` | string | No | `image` *(default)* \| `banner` \| `design` |
| `idempotency_key` | string | No | Optional replay key (or send `X-Idempotency-Key` header) |

```bash
curl -X POST http://127.0.0.1:8000/api/evaluations \
  -H "X-Idempotency-Key: launch-v1" \
  -F product_description="Cold-brew coffee concentrate in recyclable glass" \
  -F campaign_objective="Drive starter-pack trial signups" \
  -F age_min=25 -F age_max=40 \
  -F location="Austin, Texas, USA" \
  -F interests="specialty coffee, remote work" \
  -F pain_points="expensive daily cafe runs, rushed mornings" \
  -F category_familiarity=regular \
  -F question_ids=attention,clarity,relevance,credibility \
  -F persona_count=12 \
  -F image=@ad.png
```

Replays with the same `X-Idempotency-Key` and identical inputs return the cached payload with header `X-Idempotent-Replay: true` (bounded in-process cache of 100 results).

---

### `POST /api/ab-tests`

Run a within-subject **Synthetic A/B Creative Test** and return an `ABTestResult` JSON payload containing `scores_a`, `scores_b`, `pairwise`, `stats` (`ABStats`), `synthesis` (`ABSynthesisOutput`), `uncertainty`, and `trace`.

Accepts all brief fields from `/api/evaluations` plus:

| Field | Type | Required | Notes |
|---|---|---|---|
| `image_a` | file | Yes | Variant A (Control), PNG or JPEG |
| `image_b` | file | Yes | Variant B (Challenger), PNG or JPEG |
| `label_a` | string | No | Display label (default `"Creative A"`, max 80 chars) |
| `label_b` | string | No | Display label (default `"Creative B"`, max 80 chars) |
| `swap_debias` | bool | No | `true` *(default: dual-pass `(A,B)` + `(B,A)`)* or `false` *(counterbalanced single-pass)* |
| `question_ids` | string | No | Default `attention,clarity,relevance,credibility,action_intent` |

```bash
curl -X POST http://127.0.0.1:8000/api/ab-tests \
  -H "X-Idempotency-Key: northbrew-ab-1" \
  -F product_description="Cold-brew coffee concentrate in recyclable glass" \
  -F campaign_objective="Drive starter-pack trial signups" \
  -F age_min=25 -F age_max=40 \
  -F location="Austin, Texas, USA" \
  -F interests="specialty coffee, remote work" \
  -F pain_points="expensive daily cafe runs, rushed mornings" \
  -F question_ids=attention,clarity,relevance,credibility \
  -F persona_count=12 \
  -F label_a="Control" -F label_b="Challenger" \
  -F swap_debias=true \
  -F image_a=@control.jpg \
  -F image_b=@challenger.jpg
```

---

### `POST /api/runs/{evaluation_id}/probe`

Send one bounded diagnostic follow-up turn to a persona from **either** a stored Flash Poll run or a stored A/B test run. Never mutates stored scores or statistics.

**Content type:** `application/json`

```json
{
  "persona_id": "p01",
  "message": "What single piece of proof is missing for you to trust this?",
  "history": []
}
```

Response (`ProbeResponse`):

```json
{
  "reply": "Even though the $19 price is clear (o3), I still lack third-party taste validation...",
  "cited_evidence_ids": ["o3"],
  "persona_driver": "proof_needs + skepticism",
  "stance_shift": "unchanged",
  "turn_number": 1,
  "turns_remaining": 4,
  "model": "openai/gpt-4o-mini"
}
```

Enforces **`MAX_PROBE_TURNS = 5`**; turn 6 returns `422`.

---

## Health & Browser Routes

| Method & Path | Purpose |
|---|---|
| `GET /health` | Unauthenticated liveness check (used by Docker `HEALTHCHECK`). |
| `GET /ready` | Readiness check reflecting active provider configuration. |
| `GET /docs` | Interactive Swagger UI OpenAPI explorer. |
| `GET /` · `POST /evaluate` | Flash Poll web form and browser submission. |
| `GET /ab` · `POST /ab/evaluate` | Synthetic A/B Test web form and browser submission. |
| `GET /runs` | SQLite run history table (`Flash poll` & `A/B test` badges). |
| `GET /runs/{evaluation_id}` | Stored Web report (auto-dispatches Flash Poll vs. A/B). |
| `GET /runs/{evaluation_id}/live` | Live progress view for the active run. |
| `GET /runs/{evaluation_id}/status` | JSON polling endpoint (`state`, `stage_label`, `percent`, `personas_done`, `personas_total`, `redirect_url`). |
| `GET /runs/{evaluation_id}/report.pdf` | Print-ready WeasyPrint PDF export (Web parity). |
| `GET /settings` · `POST /settings` | Provider key store, model pool, and connection probe. |
| `POST /preferences/clear` | Clears remembered brief/rubric form inputs (`preferences.json`). |

---

## HTTP Error Codes

| Status | Meaning |
|---|---|
| `401` | Missing or invalid `ADTESTPRO_AUTH_TOKEN` credentials. |
| `403` | Cross-origin state-changing request blocked by CSRF check. |
| `404` | Unknown `evaluation_id` or `persona_id`. |
| `409` | Another evaluation is already running (returns `evaluation_id` and `status_url`). |
| `422` | Invalid brief, unsupported image MIME/size/pixels, unknown rubric ID, invalid `persona_count`, or probe turn limit reached. |
| `502` | Upstream LLM provider unavailable or failed (no keys/tracebacks exposed). |
| `503` | Provider not configured (add key in Settings) or WeasyPrint unavailable for PDF export. |
