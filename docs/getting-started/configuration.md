# Configuration & Environment Variables

AdTestPro splits configuration cleanly between the **Settings UI** (provider keys, Base URL, active models, timeouts) and optional **environment variables** (deployment paths, auth, concurrency, logging).

!!! note "Important: `.env` API keys are ignored by design"
    The Settings UI owns all API credentials exclusively (`settings.local.json`, mode `0600`, or the OS keychain). Setting `OPENAI_API_KEY` in your shell or `.env` does **not** make the web UI provider-ready — add and activate your key in **`/settings`**.

## Settings UI & provider presets

Each stored key can have its own **label**, **secret**, and **Base URL**, so you can switch quickly between:

| Provider | Base URL | Example model ID |
|---|---|---|
| **OpenRouter** *(default)* | *(blank → `https://openrouter.ai/api/v1`)* | `openai/gpt-4o-mini` |
| **OpenAI (direct)** | `https://api.openai.com/v1` | `gpt-4o-mini` |
| **Ollama (local)** | `http://localhost:11434/v1` | `llama3.2` / `qwen2.5` (must support JSON mode) |
| **Any OpenAI-compatible proxy** | `https://your-gateway/v1` | provider-specific model ID |

### Multi-model debiasing pool (`ADTESTPRO_MODELS`)

To hedge against single-vendor bias, select **2+ models from different vendors** in **Settings → Scoring model pool**. During scoring:

- **Flash Poll**: persona `i` uses `pool[i % len(pool)]`.
- **Synthetic A/B Test**: persona `i` uses the **exact same model** `pool[i % len(pool)]` across Creative A scoring, Creative B scoring, and both position-swapped pairwise passes — so vendor priors cancel inside paired differences (`B − A`).

Built-in curated pool candidates (`SUPPORTED_POOL_MODELS` in `app/core/settings.py`):

| Model ID | Label | Vendor | Notes |
|---|---|---|---|
| `openai/gpt-4o-mini` | GPT-4o mini | OpenAI | Proven default · cheapest OpenAI |
| `openai/gpt-5-mini` | GPT-5 mini | OpenAI | Current-gen efficient OpenAI |
| `anthropic/claude-sonnet-5` | Claude Sonnet 5 | Anthropic | Anthropic workhorse |
| `z-ai/glm-5.3-flash` | GLM 5.3 Flash | Zhipu (GLM) | Cheapest of all · 1M context |
| `deepseek/deepseek-v4-flash` | DeepSeek V4 Flash | DeepSeek | DeepSeek · cheap · 1M context |

!!! tip "Single-vendor & single-model warnings"
    If your pool has only 1 model, or 2+ models from the same vendor prefix (e.g., all `openai/*`), AdTestPro displays a warning in Settings and flags `"single-family pool"` in the **Methodology & run receipt** card.

### Dedicated vision model (`ADTESTPRO_IMAGE_MODEL`)

Creative extraction runs once per creative using a multimodal call. Set `ADTESTPRO_IMAGE_MODEL` in Settings to route image extraction to a stronger vision model while keeping high-volume persona scoring on cheap text models. If the dedicated vision model fails, AdTestPro warns and automatically falls back once to the primary model.

### OS keychain storage

By default, secrets live inside `settings.local.json` with `chmod 0600` permissions inside `ADTESTPRO_DATA_DIR`. On desktop macOS/Windows/Linux systems with a working keyring backend, you can opt in to **Store keys in the OS keychain**. In headless containers (`Dockerfile`), `ADTESTPRO_DISABLE_KEYRING=1` disables keyring probing to prevent hangs or native crypto crashes.

## Complete environment variable reference

Every environment variable read directly by `app/` is listed below:

| Variable | Default | Purpose |
|---|---|---|
| `ADTESTPRO_MODEL` | `openai/gpt-4o-mini` | Primary text model used for persona generation, synthesis, critic, and probing (and fallback when `ADTESTPRO_MODELS` is empty). |
| `ADTESTPRO_MODELS` | *(unset → `[ADTESTPRO_MODEL]`)* | Comma-separated scoring model pool rotated deterministically by persona index. |
| `ADTESTPRO_IMAGE_MODEL` | *(unset → primary model)* | Optional dedicated multimodal vision model for `extract_ad()`. |
| `ADTESTPRO_BASE_URL` | `https://openrouter.ai/api/v1` | OpenAI-compatible API endpoint (written at runtime from the active Settings key). |
| `ADTESTPRO_DATA_DIR` | repo root / `data/` | Directory storing `adtestpro.db`, `settings.local.json`, and `preferences.json`. Set to `/data` in Docker. |
| `ADTESTPRO_AUTH_TOKEN` | *(unset — local open)* | Shared secret enabling HTTP Basic / `Authorization: Bearer` auth across all routes except `/health`. **Set this whenever exposing beyond localhost.** |
| `ADTESTPRO_MAX_CONCURRENCY` | `4` | Max simultaneous in-flight LLM requests enforced by an async semaphore. |
| `ADTESTPRO_TIMEOUT_S` | `60` | Per-request LLM timeout in seconds (minimum `1.0`). |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | `300` | Wall-clock timeout for an entire Flash Poll or A/B pipeline run (`active.py` TTL adds `+120s` slack). |
| `ADTESTPRO_DISABLE_KEYRING` | *(unset; `1` in Docker)* | Kill-switch preventing OS keychain probing in headless/CI/container environments. |
| `ADTESTPRO_LOG_LEVEL` | `INFO` | Standard Python log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `ADTESTPRO_REVISION` | `unknown` | Fallback code revision string stamped in run traces when `.git` is absent (baked at Docker build time). |
| `ADTESTPRO_HIDE_WATERMARK` | *(unset — watermark shown)* | Set to `1` (`true`/`yes`/`on`) to disable the faint diagonal `AdTestPro · adtest.pro` watermark on exported Flash Poll and A/B PDF reports (for commercial / white-label deployments). |
| `ALLOWED_ORIGINS` | `http://localhost:8000,http://127.0.0.1:8000` | Comma-separated origins allowed by FastAPI CORS configuration. |
