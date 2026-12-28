"""Network boundary: optional shared-token auth, same-origin writes, safe headers.

Local single-user default: no ADTESTPRO_AUTH_TOKEN means no auth (dev convenience).
Set it (and expose the app beyond localhost) to require HTTP Basic / Bearer.
Browser pages get the native Basic prompt; API clients can send Bearer.
"""

from __future__ import annotations

import base64
import binascii
import logging
import os
import secrets
from urllib.parse import urlsplit

from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse

logger = logging.getLogger("adtestpro.security")

AUTH_ENV = "ADTESTPRO_AUTH_TOKEN"
OPEN_PATHS = {"/health"}  # Docker healthcheck stays unauthenticated
DOCS_PATHS = {"/docs", "/docs/oauth2-redirect", "/redoc"}
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
SAFE_FETCH_SITES = {"same-origin", "none"}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    # Inline script/style are already used by the shell; this still pins every
    # source to this origin (plus data:/blob: for local image previews) and
    # blocks external exfiltration.
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; "
        "form-action 'self'"
    ),
}

# Scoped exclusively to FastAPI's interactive OpenAPI docs (/docs, /redoc),
# which load Swagger UI / ReDoc bundles from jsDelivr.
DOCS_CSP = (
    "default-src 'self'; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "font-src 'self' data: https://cdn.jsdelivr.net; "
    "worker-src 'self' blob:; "
    "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
)


def auth_token() -> str:
    return os.getenv(AUTH_ENV, "").strip()


def _presented_token(request: Request) -> str:
    """Bearer token, or the password half of Basic (username is ignored)."""
    scheme, _, value = request.headers.get("authorization", "").partition(" ")
    value = value.strip()
    if scheme.lower() == "bearer":
        return value
    if scheme.lower() == "basic" and value:
        try:
            decoded = base64.b64decode(value, validate=True).decode("utf-8", "replace")
        except (binascii.Error, ValueError):
            return ""
        return decoded.partition(":")[2]
    return ""


def authorized(request: Request) -> bool:
    token = auth_token()
    if not token:
        return True  # single-user local default: nothing to check
    return secrets.compare_digest(_presented_token(request), token)


def same_origin(request: Request) -> bool:
    """Reject cross-site writes (CSRF).

    Origin is authoritative when the browser sends one. Sandboxed preview panes
    send `Origin: null`, so there the fetch-metadata hint is the only signal.
    Non-browser clients (curl, tests) send neither and are not CSRF-able.
    """
    host = request.headers.get("host", "").strip().lower()
    fwd_host = request.headers.get("x-forwarded-host", "").strip().lower()
    origin = request.headers.get("origin")
    if origin and origin != "null":
        netloc = urlsplit(origin).netloc.lower()
        return (bool(host) and netloc == host) or (bool(fwd_host) and netloc == fwd_host)
    site = request.headers.get("sec-fetch-site", "").strip().lower()
    if not site:
        return origin is None  # opaque origin with no hint is refused
    return site in SAFE_FETCH_SITES


def _finish(response, path: str):
    for key, value in SECURITY_HEADERS.items():
        if key == "Content-Security-Policy" and path in DOCS_PATHS:
            response.headers.setdefault(key, DOCS_CSP)
        else:
            response.headers.setdefault(key, value)
    if not path.startswith("/static/"):
        response.headers.setdefault("Cache-Control", "no-store")  # settings can hold a key
    return response


async def security_middleware(request: Request, call_next):
    from app.cloud.context import (
        CLOUD_USER_HEADER,
        internal_proxy_secret,
        is_cloud_mode,
        verify_user_header,
    )

    path = request.url.path
    if request.method == "OPTIONS":  # CORS preflight must pass through untouched
        return _finish(await call_next(request), path)
    if path not in OPEN_PATHS:
        if is_cloud_mode():
            # Static GET/HEAD assets are publicly served for the gateway /auth pages (no traversal).
            is_public_static = (
                request.method in ("GET", "HEAD")
                and path.startswith("/static/")
                and ".." not in path
            )
            if not is_public_static:
                user = verify_user_header(
                    request.headers.get(CLOUD_USER_HEADER),
                    internal_proxy_secret(),
                )
                if user is None:
                    logger.warning("refused unsigned cloud engine request %s %s", request.method, path)
                    return _finish(PlainTextResponse("Direct engine access denied.", status_code=403), path)
                request.state.cloud_user = user
                if path in ("/openapi.json", "/docs", "/redoc", "/settings"):
                    return _finish(PlainTextResponse("Not found.", status_code=404), path)
                if path in ("/api/evaluations", "/api/ab-tests"):
                    return _finish(
                        JSONResponse(
                            status_code=403,
                            content={"detail": "Programmatic API is disabled in AdTestPro Cloud v1. Use the web interface."},
                        ),
                        path,
                    )
        elif not authorized(request):
            response = PlainTextResponse("Authentication required.", status_code=401)
            response.headers["WWW-Authenticate"] = 'Basic realm="AdTestPro", charset="UTF-8"'
            return _finish(response, path)
        if request.method in UNSAFE_METHODS and not same_origin(request):
            # Header values only: enough to diagnose a proxy/preview pane, no secrets.
            logger.warning("refused %s %s origin=%r host=%r sec-fetch-site=%r",
                           request.method, path, request.headers.get("origin"),
                           request.headers.get("host"), request.headers.get("sec-fetch-site"))
            return _finish(PlainTextResponse("Cross-origin request refused.", status_code=403), path)
    return _finish(await call_next(request), path)
