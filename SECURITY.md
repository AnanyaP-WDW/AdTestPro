# Security Policy

## Supported Versions

Security fixes are applied to the latest release on the default branch.

| Version | Supported |
| --- | --- |
| 2.x | Yes |
| < 2.0 | No |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Instead, report vulnerabilities privately via either:

1. **GitHub Private Vulnerability Reporting** (preferred): use the **Report a vulnerability** button in the repository's **Security** tab.
2. **Email**: send details to **support@adtestpro.com** with the subject `[Security] AdTestPro: <short summary>`.

Include reproduction steps, affected files or endpoints, and potential impact. We aim to acknowledge reports within 48 hours and provide a remediation timeline shortly after.

## Security Model & Self-Hosting Boundaries

- **Loopback by default**: `docker-compose.yml` binds `127.0.0.1:8000:8000` so unauthenticated local instances are not exposed to the LAN.
- **Optional shared-token authentication**: Set `ADTESTPRO_AUTH_TOKEN` before exposing AdTestPro beyond localhost. All routes except `/health` then require HTTP Basic (password = token) or `Authorization: Bearer <token>`.
- **CSRF protection**: State-changing requests (`POST`/`PUT`/`PATCH`/`DELETE`) enforce same-origin validation via `Origin` / `Host` and `Sec-Fetch-Site`. Behind a reverse proxy, preserve the original `Host` header.
- **Credential storage**: Provider API keys are managed in the Settings UI and stored in gitignored `settings.local.json` (mode `0600`) or optionally in the OS keychain (`keyring`). Keys are never read from `.env` by the web app and never logged.
- **Data minimization**: Uploaded ad creatives are analyzed in memory and never stored verbatim between runs; only a bounded report thumbnail is saved in local SQLite (`adtestpro.db`). Run logs contain IDs, stage timings, token counts, and estimated cost only.
- **Security headers**: Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, a strict `Content-Security-Policy`, and `Cache-Control: no-store` for dynamic routes.
