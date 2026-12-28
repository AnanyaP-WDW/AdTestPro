# AdTestPro Cloud Deployment Adapter

Optional multi-tenant SaaS deployment stack for **AdTestPro Cloud** (`https://app.adtest.pro` + `https://studio.adtest.pro`), built on top of the open-source AdTestPro core behind `ADTESTPRO_CLOUD_MODE=1`.

> **Self-hosted open-source users:** You do **not** need anything in `cloud/`. Use the root `Dockerfile` and `docker-compose.yml` as usual.

## Architecture

- **`cloud-gateway`** (Node 22 / Hono, port `3000` public, port `3001` internal-only):
  - Better Auth session management + SSR `/auth` pages
  - Resend transactional email (`fetch`, zero SDK)
  - Kelviq Merchant of Record checkout, Customer Portal (`?token=`), webhooks, and dual-path pull-sync
  - PostgreSQL 16 expiry-first credit ledger (`pg_advisory_xact_lock`)
  - Streaming reverse proxy injecting HMAC-signed `X-Cloud-User` headers
- **`adtestpro-engine`** (Python 3.11 / FastAPI, port `8000` internal-only):
  - Multi-tenant `evaluation_runs` & `user_preferences` in PostgreSQL 16
  - Per-user active slot + immediate `303 -> /runs/{id}/live` redirect (avoids Cloudflare 524 timeouts)
  - Offloaded WeasyPrint PDF export (Pro subscribers receive watermark-free PDFs)
  - Atomic server-side Persona Probe cap (25 turns/run)
- **`better-auth-studio`** (port `3002`): Admin dashboard locked behind Cloudflare Zero Trust OTP.

## Local End-to-End Stack

```bash
docker compose -f cloud/docker-compose.local.yml up --build
# Open http://localhost:3000 (verification links print to cloud-gateway stderr when RESEND_API_KEY is blank)
```

## Coolify Production Deployment

1. Provision a Coolify Managed **PostgreSQL 16** database and copy its internal `DATABASE_URL`.
2. Configure **Resend** DNS records (SPF, DKIM, DMARC — DNS Only in Cloudflare) for `adtest.pro`.
3. Create your Pro Monthly plan (`pro-monthly`) and webhook (`https://app.adtest.pro/api/webhooks/kelviq`) in **Kelviq Sandbox** first.
4. Create a Coolify Docker Compose resource pointing to this repo:
   - **Base Directory**: `/`
   - **Docker Compose Location**: `/cloud/docker-compose.coolify.yml`
   - Assign `https://app.adtest.pro` -> `cloud-gateway` (`:3000`)
   - Assign `https://studio.adtest.pro` -> `better-auth-studio` (`:3002`)
   - Leave `adtestpro-engine` unassigned (internal network only)
   - Set environment variables from `cloud/.env.example` (generate two distinct `openssl rand -hex 32` secrets for `BETTER_AUTH_SECRET` and `INTERNAL_PROXY_SECRET`).
5. Configure **Cloudflare Edge**:
   - SSL/TLS mode = **Full (strict)**
   - WAF Rate Limit: `(http.host eq "app.adtest.pro" and starts_with(http.request.uri.path, "/api/auth/"))` → 10 req / 10s per IP → Block
   - Cache Rules:
     - Bypass cache on `(http.host eq "app.adtest.pro" and starts_with(http.request.uri.path, "/api/"))`
     - Cache eligible (1 yr edge TTL) on `(http.host eq "app.adtest.pro" and starts_with(http.request.uri.path, "/static/"))`
   - Zero Trust Access: lock `studio.adtest.pro` behind One-Time PIN allowlisting only your admin email.
6. Verify the full Kelviq Sandbox billing loop (signup → verify email → 6 trial credits → run → upgrade → 100 monthly credits + watermark-free PDF → portal cancel → monthly revoked while permanent credits remain → same-day re-subscribe).
7. Cut over to `KELVIQ_ENV=production` with Production Server API Key, Production Webhook Secret, and an OpenRouter monthly spend cap.
