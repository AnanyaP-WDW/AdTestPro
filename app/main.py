from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Load project-root .env for local runs (compose supplies env separately; existing env wins).
load_dotenv(BASE_DIR.parent / ".env", override=False)

# Terminal-visible logs: timestamped, level from env (default INFO so per-run
# eval/status/tokens/cost lines show under `uvicorn app.main:app --reload`).
logging.basicConfig(
    level=os.getenv("ADTESTPRO_LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)-5s %(name)s %(message)s",
    force=True,
)

# Ensure static dir exists so clean checkouts mount safely.
(BASE_DIR / "static").mkdir(parents=True, exist_ok=True)
(BASE_DIR / "templates").mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="AdTestPro",
    description="Experimental creative-screening signal (not a replacement for human research).",
    version="2.0.0",
    docs_url=None,
)


@app.get("/docs", include_in_schema=False)
def swagger_docs():
    from app.cloud.context import is_cloud_mode

    if is_cloud_mode():
        return PlainTextResponse("Not found.", status_code=404)
    return get_swagger_ui_html(
        openapi_url=app.openapi_url or "/openapi.json",
        title=f"{app.title} — API docs",
        swagger_favicon_url="/static/logo.svg",
    )


def _cors_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000")
    return [o.strip() for o in raw.split(",") if o.strip()]


_origins = _cors_origins()
# Wildcard origins with credentials is unsafe; drop credentials when wildcard is used.
_allow_credentials = "*" not in _origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=_allow_credentials,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

from app.security import security_middleware  # noqa: E402


# Outermost middleware: auth + CSRF + headers (CORS sits inside it).
@app.middleware("http")
async def _security(request: Request, call_next):
    return await security_middleware(request, call_next)


templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

from app.routers.evaluations import router as evaluations_router  # noqa: E402
from app.routers.pages import router as pages_router  # noqa: E402

app.include_router(evaluations_router)
app.include_router(pages_router)
app.state.templates = templates

# Runtime provider settings (Settings UI) override env; empty file = env as-is.
# In cloud mode (ADTESTPRO_CLOUD_MODE=1), the server environment owns provider
# credentials and settings.local.json is never loaded (prevents popping OPENAI_API_KEY).
from app.cloud.context import is_cloud_mode as _is_cloud_mode  # noqa: E402
from app.core.settings import ProviderSettings as _ProviderSettings  # noqa: E402
from app.core.settings import apply_settings as _apply_settings  # noqa: E402
from app.core.settings import load_settings as _load_settings  # noqa: E402
from app.core.settings import resolve_base_url as _resolve_base_url  # noqa: E402

if _is_cloud_mode():
    app.state.provider_settings = _ProviderSettings()
else:
    app.state.provider_settings = _load_settings()
    _apply_settings(app.state.provider_settings)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/ready")
def readiness_check():
    # Fails with a clear error when required config is absent; /health stays offline-safe.
    if _is_cloud_mode():
        if not os.getenv("OPENAI_API_KEY", "").strip():
            return {"ready": False, "missing": ["api_key"]}
        return {"ready": True}
    # Readiness is store-driven in OSS mode: the env key is not consulted (see settings.py).
    settings = app.state.provider_settings
    if not settings.is_configured:
        return {"ready": False, "missing": ["api_key"]}
    return {"ready": True, "model": settings.effective_model(),
            "base_url": _resolve_base_url(settings.effective_base_url())}
