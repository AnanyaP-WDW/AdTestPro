# Self-Hosting & Security

AdTestPro is designed as a **single-user, local-first creative screening tool** with strict server-side boundaries so you never leak API keys, uploaded creatives, or unauthenticated compute.

## Network & authentication boundaries

| Control | Behavior |
|---|---|
| **Loopback default** | `docker-compose.yml` and `scripts/install.sh` bind `127.0.0.1:8000:8000` so local setups are never exposed to your LAN accidentally. |
| **Shared-token auth** | When `ADTESTPRO_AUTH_TOKEN` is set, **every route except `/health`** requires either `Authorization: Bearer <token>` or HTTP Basic auth (any username, password = token). Verified with constant-time `secrets.compare_digest`. Passing a non-localhost `--bind` to `scripts/install.sh` automatically generates a 256-bit token saved in `~/.adtestpro/.env` (`0600`). |
| **Same-origin CSRF protection** | Every `POST`/`PUT`/`PATCH`/`DELETE` request checks `Origin` against `Host` and validates `Sec-Fetch-Site` (`same-origin` or `none`). Cross-origin writes are rejected with `403`. |
| **Strict Content-Security-Policy** | App pages enforce `default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'` — blocking external scripts, fonts, and exfiltration. |
| **Scoped API docs CSP** | Only `/docs`, `/redoc`, and `/docs/oauth2-redirect` receive a relaxed `DOCS_CSP` allowing FastAPI's Swagger UI / ReDoc bundles from `cdn.jsdelivr.net`. |
| **Security headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `Cache-Control: no-store` are attached to responses. |

## Deploying behind a reverse proxy

If you expose AdTestPro over HTTPS on a private domain (e.g., Caddy, Nginx, or Cloudflare Tunnel):

1. Set a strong random `ADTESTPRO_AUTH_TOKEN`.
2. **Preserve the original `Host` header** so same-origin CSRF checks succeed.
3. Update `ALLOWED_ORIGINS` to match your HTTPS origin (e.g., `https://screening.internal.example`).
4. Keep the Docker container bound to `127.0.0.1:8000` on the host.

Example Caddy snippet:

```caddy
screening.example.com {
    reverse_proxy 127.0.0.1:8000 {
        header_up Host {host}
    }
}
```

## Data persistence & privacy

All runtime files live inside `ADTESTPRO_DATA_DIR` (volume `/data` in Docker):

- **`adtestpro.db`** — SQLite WAL database (`chmod 0600`) storing run metadata, structured result JSON, and bounded thumbnails (`320px` for ads, `1000px` for banners/design comps). **Original full-resolution uploads are never written to disk.**
- **`settings.local.json`** — Named provider keys (`chmod 0600`, gitignored), Base URLs, and model selections.
- **`preferences.json`** — Remembered brief text, rubric selections, and panel size (never stores creatives).

## Logging guarantees

Structured pipeline logs record **only** run IDs, terminal status/verdict, elapsed milliseconds, LLM call counts, token counts, estimated cost, and warning count — **never** API keys, uploaded image bytes, or persona profiles.

## One-run-at-a-time concurrency guard

Because settings and SQLite history are server-global, AdTestPro permits **one active evaluation per process** (`app/core/active.py`):

- Browser visitors submitting while a run is active are redirected (`303`) to `/runs/{active_id}/live?busy=1`.
- API callers receive HTTP `409 Conflict` with the active `evaluation_id` and `status_url`.
- In-flight runs are shielded via `asyncio.shield`, so closing or refreshing the browser tab never cancels or loses a run.
- Stale entries auto-expire after `ADTESTPRO_PIPELINE_TIMEOUT_S + 120s`.

## Reporting vulnerabilities

See [`SECURITY.md`](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/SECURITY.md) for coordinated vulnerability disclosure.
