"""A2: browser pages. Same validation as the API; thin rendering only."""

from __future__ import annotations

import asyncio
import base64
import io
import os
from dataclasses import replace
from typing import Optional

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from pydantic import ValidationError

from app.cloud import credits_client
from app.cloud.context import (
    CloudUser,
    ab_test_cost,
    current_cloud_user,
    flash_poll_cost,
    is_cloud_mode,
    trial_credits_amount,
)
from app.cloud.credits_client import CreditReserveError
from app.core.pipeline import (
    MAX_IMAGE_BYTES,
    MAX_PERSONAS,
    PERSONA_COUNT,
    QUESTION_IDS,
    QUESTIONS,
    BriefInvalid,
    normalize_kind,
    run_pipeline,
    select_questions,
    verify_image,
)
from app.core.active import ACTIVE, DEFAULT_SCOPE, consume_task_error, new_ab_run_id, new_run_id
from app.core.ab_pipeline import run_ab_pipeline
from app.core.media import KIND_LABELS
from app.core.models import ABTestResult, AudienceBrief, EvaluationResult
from app.core import runs as runs_store
from app.core import prefs as prefs_store
from app.core.runs import RunRecordError
from app.core.settings import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    ApiKey,
    ProviderSettings,
    apply_settings,
    base_url_error,
    key_looks_wrong,
    mismatch_warnings,
    new_key_id,
    probe_connection,
    resolve_base_url,
    save_settings,
)
from app.report.ab_view import build_ab_report_view
from app.report.pdf import engine_available, render_pdf, watermark_data_uri, watermark_enabled
from app.report.view import (
    QUESTION_LABELS,
    STATUS_LABELS,
    build_report_view,
)

router = APIRouter(tags=["pages"])

THUMB_MAX_PX = 320  # bounded report thumbnail; originals are never stored
LARGE_THUMB_MAX_PX = 1000  # banners/design comps must stay legible at native scale
REFUNDABLE_STATUSES = frozenset({"pipeline_error", "budget_exhausted", "insufficient_evidence"})

_pdf_sem: Optional[asyncio.Semaphore] = None
_pdf_sem_loop: Optional[asyncio.AbstractEventLoop] = None
# Strong references to in-flight background tasks (prevents premature GC).
_BACKGROUND_TASKS: set[asyncio.Task] = set()


def _track_background_task(task: asyncio.Task) -> None:
    _BACKGROUND_TASKS.add(task)
    task.add_done_callback(_BACKGROUND_TASKS.discard)
    task.add_done_callback(consume_task_error)


def _pdf_semaphore() -> asyncio.Semaphore:
    global _pdf_sem, _pdf_sem_loop
    loop = asyncio.get_running_loop()
    if _pdf_sem is None or _pdf_sem_loop is not loop:
        _pdf_sem = asyncio.Semaphore(2)
        _pdf_sem_loop = loop
    return _pdf_sem


async def _render_pdf_async(html: str) -> bytes:
    """Offload synchronous WeasyPrint rendering so multi-tenant event loop never stalls."""
    async with _pdf_semaphore():
        return await asyncio.to_thread(render_pdf, html)


def _templates(request: Request):
    return request.app.state.templates


def _cloud_ctx(request: Request) -> dict:
    cloud = is_cloud_mode()
    user = current_cloud_user(request) if cloud else None
    return {
        "cloud_mode": cloud,
        "cloud_user": user,
        "trial_credits": trial_credits_amount(),
    }


def _render(request: Request, template_name: str, ctx: dict, *, status_code: int = 200):
    merged = {**_cloud_ctx(request), **ctx}
    return _templates(request).TemplateResponse(request, template_name, merged, status_code=status_code)


def _scope(request: Request) -> tuple[str, Optional[str], Optional[CloudUser]]:
    """Return (active_scope_key, runs_user_id, cloud_user)."""
    if is_cloud_mode():
        user = current_cloud_user(request)
        if user is None:
            raise PermissionError("cloud user context missing")
        return user.uid, user.uid, user
    return DEFAULT_SCOPE, None, None


async def _db_call(fn, *args, **kwargs):
    """Offload blocking Postgres I/O off the asyncio event loop in cloud mode."""
    if is_cloud_mode():
        return await asyncio.to_thread(fn, *args, **kwargs)
    return fn(*args, **kwargs)


def _readiness(request: Request) -> tuple[bool, list[str]]:
    """Provider is ready iff a stored API key is active (or server env key in cloud mode)."""
    if is_cloud_mode():
        if os.getenv("OPENAI_API_KEY", "").strip() or getattr(request.app.state, "llm_client", None) is not None:
            return True, []
        return False, ["Cloud LLM provider"]
    settings = getattr(request.app.state, "provider_settings", None) or ProviderSettings()
    if settings.is_configured:
        return True, []
    return False, ["Provider API key"]


def _app_css() -> str:
    """Inline the app stylesheet so the PDF renders without fetching URLs."""
    try:
        from pathlib import Path
        return (Path(__file__).resolve().parents[1] / "static" / "app.css").read_text(encoding="utf-8")
    except OSError:
        return ""


def _asset_data_uri(filename: str) -> str:
    """Inline a repo asset (e.g. the logo) as a data URI for the PDF cover."""
    try:
        from pathlib import Path
        raw = (Path(__file__).resolve().parents[2] / "assets" / filename).read_bytes()
        return "data:image/svg+xml;base64," + base64.b64encode(raw).decode("ascii")
    except OSError:
        return ""


def _thumbnail_uri(content: bytes, mime: str, max_px: int = THUMB_MAX_PX) -> Optional[str]:
    """Bounded in-memory thumbnail as a data URI. Never exposes files or paths."""
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(content))
        img.thumbnail((max_px, max_px))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=70)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def _field_errors(form: dict) -> dict[str, str]:
    """Field-specific validation at the browser boundary (parity with client)."""
    errs: dict[str, str] = {}
    for key in ("product_description", "campaign_objective", "location", "interests", "pain_points"):
        if not str(form.get(key, "") or "").strip():
            errs[key] = "This field is required."
    try:
        amin, amax = int(form.get("age_min")), int(form.get("age_max"))
    except (TypeError, ValueError):
        errs["age_min"] = "Ages must be numbers between 13 and 100."
    else:
        if not (13 <= amin <= 100):
            errs["age_min"] = "Min age must be 13–100."
        if not (13 <= amax <= 100):
            errs["age_max"] = "Max age must be 13–100."
        if amin > amax:
            errs["age_max"] = "Max age must be ≥ min age."
    return errs


@router.get("/", response_class=HTMLResponse)
async def form_page(request: Request):
    scope_key, user_id, cloud_user = _scope(request)
    active = ACTIVE.current(scope_key)
    if active is not None:
        # One run at a time per user: land on the live view.
        return RedirectResponse(url=f"/runs/{active.evaluation_id}/live", status_code=303)
    ready, missing = _readiness(request)
    prefs = await _db_call(prefs_store.load_prefs, user_id=user_id)
    user_max = cloud_user.max_personas if cloud_user else MAX_PERSONAS
    default_n = min(prefs_store.persona_count(prefs, PERSONA_COUNT), user_max)
    return _render(request, "form.html", {
        "ready": ready, "ready_missing": missing, "nav": "evaluate",
        "form_values": prefs_store.form_values(prefs), "field_errors": {},
        "selected_questions": prefs_store.question_ids(prefs),
        "question_ids_list": QUESTION_IDS,
        "q_texts": {q.id: q.text for q in QUESTIONS.values()},
        "persona_count_default": default_n,
        "persona_count_max": user_max,
        "creative_kind": prefs_store.creative_kind(prefs),
    })


@router.post("/preferences/clear")
async def clear_preferences(request: Request):
    """Forget the remembered evaluation-form inputs (never stored the image)."""
    _, user_id, _ = _scope(request)
    await _db_call(prefs_store.clear_prefs, user_id=user_id)
    return RedirectResponse(url="/", status_code=303)


def _render_form_error(request: Request, status: int, title: str, errors: dict[str, str],
                       form_values: dict, qids: list[str], creative_kind: str = "image",
                       billing_error: Optional[str] = None):
    ready, missing = _readiness(request)
    cloud_user = current_cloud_user(request) if is_cloud_mode() else None
    user_max = cloud_user.max_personas if cloud_user else MAX_PERSONAS
    return _render(request, "form.html", {
        "ready": ready, "ready_missing": missing, "nav": "evaluate",
        "submit_error": title, "field_errors": errors, "form_values": form_values,
        "selected_questions": qids,
        "question_ids_list": QUESTION_IDS,
        "q_texts": {q.id: q.text for q in QUESTIONS.values()},
        "persona_count_default": PERSONA_COUNT, "persona_count_max": user_max,
        "creative_kind": creative_kind,
        "billing_error": billing_error,
    }, status_code=status)


def _results_ctx(result, qids: list[str], thumb_uri, persona_count_fallback: int = 0,
                 pdf_available: bool = False) -> dict:
    """Shared report context for fresh runs and stored history (results.html + PDF)."""
    ctx = build_report_view(result, qids)
    ctx["thumb_uri"] = thumb_uri
    ctx["pdf_available"] = pdf_available
    if not ctx["panel_size"]:
        ctx["panel_size"] = persona_count_fallback
    return ctx


@router.post("/evaluate", response_class=HTMLResponse)
async def evaluate_page(
    request: Request,
    product_description: str = Form(...),
    campaign_objective: str = Form(...),
    age_min: int = Form(...),
    age_max: int = Form(...),
    location: str = Form(...),
    interests: str = Form(""),
    pain_points: str = Form(""),
    category_familiarity: str = Form("casual"),
    gender_constraint: Optional[str] = Form(None),
    price_sensitivity: Optional[str] = Form(None),
    brand_familiarity: Optional[str] = Form(None),
    persona_count: int = Form(PERSONA_COUNT),
    creative_kind: str = Form("image"),
    image: UploadFile = File(...),
):
    tpl = _templates(request)
    form = await request.form()
    # Accept repeated fields (browser checkboxes) and comma-joined strings (API parity).
    qids: list[str] = []
    for q in form.getlist("question_ids"):
        qids.extend(s.strip() for s in str(q).split(",") if s.strip())
    brief_data = {
        "product_description": product_description, "campaign_objective": campaign_objective,
        "age_min": age_min, "age_max": age_max, "location": location,
        "interests": interests, "pain_points": pain_points,
        "category_familiarity": category_familiarity,
        "gender_constraint": gender_constraint or None,
        "price_sensitivity": price_sensitivity or None,
        "brand_familiarity": brand_familiarity or None,
    }
    keep = dict(brief_data, persona_count=persona_count, creative_kind=creative_kind)

    scope_key, user_id, cloud_user = _scope(request)
    cloud = is_cloud_mode()
    user_max = cloud_user.max_personas if cloud_user else MAX_PERSONAS

    # Boundary validation before any LLM call or credit deduction; values preserved on failure.
    errors = _field_errors(brief_data)
    try:
        kind = normalize_kind(creative_kind)
    except ValueError:
        kind = "image"
        errors["creative_kind"] = "Pick a supported creative type."
    if not (1 <= persona_count <= MAX_PERSONAS):
        errors["persona_count"] = f"Panel size must be between 1 and {MAX_PERSONAS}."
    elif cloud_user and persona_count > user_max:
        errors["persona_count"] = (
            f"Free accounts support up to {user_max} personas. Upgrade to Pro for panels up to {MAX_PERSONAS}."
        )
    if not qids:
        errors["question_ids"] = "Select at least one question."
    else:
        try:
            select_questions(qids)
        except BriefInvalid as e:
            errors["question_ids"] = str(e)
    if errors:
        return _render_form_error(request, 422, "Fix the highlighted fields and resubmit.",
                                  errors, keep, qids, kind)

    # Remember the valid inputs for next time (never the image).
    try:
        await _db_call(prefs_store.save_prefs, prefs_store.snapshot(keep, persona_count, qids), user_id=user_id)
    except Exception:
        pass  # a read-only data dir or transient prefs write must never break a run

    active = ACTIVE.current(scope_key)
    if active is not None:
        return RedirectResponse(url=f"/runs/{active.evaluation_id}/live?busy=1",
                                status_code=303)

    content = await image.read(MAX_IMAGE_BYTES + 2)
    try:
        content, mime, checksum = verify_image(content, image.filename or "upload",
                                               image.content_type or "application/octet-stream")
    except Exception as e:
        return _render_form_error(request, 422, "The creative could not be used.",
                                  {"image": str(e)}, keep, qids, kind)

    eid = new_run_id()
    client = getattr(request.app.state, "llm_client", None)

    if cloud and cloud_user is not None:
        if ACTIVE.is_globally_busy(scope_key):
            return _render_form_error(
                request, 503,
                "AdTestPro Cloud is at peak capacity right now. Please retry in a moment.",
                {}, keep, qids, kind,
            )
        cost = flash_poll_cost(persona_count)
        try:
            await credits_client.reserve_credits(cloud_user.uid, eid, "flash_poll", cost)
        except CreditReserveError as e:
            status = 402 if e.code == "insufficient_credits" else (403 if e.code == "email_unverified" else 503)
            return _render_form_error(request, status, e.message, {}, keep, qids, kind, billing_error=e.code)

        if not ACTIVE.claim(eid, kind=kind, panel_size=persona_count, questions=len(qids), scope_key=scope_key):
            await credits_client.refund_credits(cloud_user.uid, eid)
            current = ACTIVE.current(scope_key)
            target = f"/runs/{current.evaluation_id}/live?busy=1" if current else "/"
            return RedirectResponse(url=target, status_code=303)

        uid = cloud_user.uid

        async def _run_cloud_tracked() -> None:
            try:
                result = await run_pipeline(
                    brief_data=brief_data, image=content,
                    filename=image.filename or "upload",
                    content_type=mime,
                    question_ids=qids, client=client, persona_count=persona_count,
                    kind=kind, evaluation_id=eid, progress=ACTIVE.progress_callback(scope_key),
                )
                if result.status in REFUNDABLE_STATUSES:
                    refunded = await credits_client.refund_credits(uid, eid)
                    ACTIVE.record_failure(
                        eid,
                        "Evaluation provider failed to complete this run.",
                        refunded=refunded,
                        scope_key=scope_key,
                    )
                    return
                thumb = _thumbnail_uri(
                    content, mime,
                    LARGE_THUMB_MAX_PX if kind in ("banner", "design") else THUMB_MAX_PX)
                recorded = await asyncio.to_thread(runs_store.record, result, thumb, user_id=uid)
                if recorded is None:
                    refunded = await credits_client.refund_credits(uid, eid)
                    ACTIVE.record_failure(
                        eid,
                        "Could not save evaluation report.",
                        refunded=refunded,
                        scope_key=scope_key,
                    )
                    return
                await credits_client.settle_credits(uid, eid)
            except asyncio.CancelledError:
                try:
                    refunded = await asyncio.shield(credits_client.refund_credits(uid, eid))
                except Exception:
                    refunded = False
                ACTIVE.record_failure(
                    eid,
                    "Evaluation was interrupted by a server restart.",
                    refunded=refunded,
                    scope_key=scope_key,
                )
                raise
            except Exception:
                refunded = await credits_client.refund_credits(uid, eid)
                ACTIVE.record_failure(
                    eid,
                    "Evaluation failed unexpectedly. Check inputs and retry.",
                    refunded=refunded,
                    scope_key=scope_key,
                )
            finally:
                ACTIVE.finish(eid, scope_key=scope_key)

        task = asyncio.create_task(_run_cloud_tracked())
        _track_background_task(task)
        # Immediate 303 redirect avoids Cloudflare 524 (100s) timeout on long runs.
        return RedirectResponse(url=f"/runs/{eid}/live", status_code=303)

    if not ACTIVE.claim(eid, kind=kind, panel_size=persona_count, questions=len(qids)):
        current = ACTIVE.current()
        target = f"/runs/{current.evaluation_id}/live?busy=1" if current else "/"
        return RedirectResponse(url=target, status_code=303)

    async def _run_tracked() -> tuple[EvaluationResult, Optional[str], Optional[str]]:
        try:
            result = await run_pipeline(
                brief_data=brief_data, image=content,
                filename=image.filename or "upload",
                content_type=mime,
                question_ids=qids, client=client, persona_count=persona_count,
                kind=kind, evaluation_id=eid, progress=ACTIVE.update,
            )
            thumb = _thumbnail_uri(
                content, mime,
                LARGE_THUMB_MAX_PX if kind in ("banner", "design") else THUMB_MAX_PX)
            return result, thumb, runs_store.record(result, thumb)
        finally:
            ACTIVE.finish(eid)

    # Shielded task: leaving the page (or the server cancelling the request)
    # does not lose the run — it still records, and the live view follows it.
    task = asyncio.create_task(_run_tracked())
    task.add_done_callback(consume_task_error)
    try:
        result, thumb_uri, recorded = await asyncio.shield(task)
    except Exception:
        # Safe error page: never expose raw tracebacks outward.
        return _render(request, "results.html",
                       {"error": "Evaluation failed. Check inputs and retry.",
                        "result": None, "ready": _readiness(request)[0],
                        "nav": "evaluate", "form_values": keep}, status_code=502)
    ctx = {
        "error": None, "ready": _readiness(request)[0], "nav": "evaluate",
        **_results_ctx(result, qids, thumb_uri, persona_count,
                       pdf_available=(recorded is not None and engine_available())),
    }
    return _render(request, "results.html", ctx)


# ---------------------------------------------------------------- A/B creative test

def _ab_results_ctx(
    result: ABTestResult,
    qids: list[str],
    thumb_uri_a: Optional[str],
    thumb_uri_b: Optional[str],
    persona_count_fallback: int = 0,
    pdf_available: bool = False,
) -> dict:
    ctx = build_ab_report_view(result, qids)
    ctx["thumb_uri_a"] = thumb_uri_a
    ctx["thumb_uri_b"] = thumb_uri_b
    ctx["pdf_available"] = pdf_available
    if not ctx["panel_size"]:
        ctx["panel_size"] = persona_count_fallback
    return ctx


def _render_ab_form_error(
    request: Request,
    status: int,
    title: str,
    errors: dict[str, str],
    form_values: dict,
    qids: list[str],
    creative_kind: str = "image",
    swap_debias: bool = True,
    billing_error: Optional[str] = None,
):
    ready, missing = _readiness(request)
    cloud_user = current_cloud_user(request) if is_cloud_mode() else None
    user_max = cloud_user.max_personas if cloud_user else MAX_PERSONAS
    return _render(request, "ab_form.html", {
        "ready": ready, "ready_missing": missing, "nav": "ab",
        "submit_error": title, "field_errors": errors, "form_values": form_values,
        "selected_questions": qids,
        "question_ids_list": QUESTION_IDS,
        "q_texts": {q.id: q.text for q in QUESTIONS.values()},
        "persona_count_default": form_values.get("persona_count", PERSONA_COUNT),
        "persona_count_max": user_max,
        "creative_kind": creative_kind,
        "swap_debias": swap_debias,
        "billing_error": billing_error,
    }, status_code=status)


@router.get("/ab", response_class=HTMLResponse)
async def ab_form_page(request: Request):
    scope_key, user_id, cloud_user = _scope(request)
    active = ACTIVE.current(scope_key)
    if active is not None:
        return RedirectResponse(url=f"/runs/{active.evaluation_id}/live", status_code=303)
    ready, missing = _readiness(request)
    prefs = await _db_call(prefs_store.load_prefs, user_id=user_id)
    form_vals = prefs_store.form_values(prefs)
    form_vals.setdefault("label_a", "Creative A")
    form_vals.setdefault("label_b", "Creative B")
    user_max = cloud_user.max_personas if cloud_user else MAX_PERSONAS
    default_n = min(prefs_store.persona_count(prefs, PERSONA_COUNT), user_max)
    return _render(request, "ab_form.html", {
        "ready": ready, "ready_missing": missing, "nav": "ab",
        "form_values": form_vals, "field_errors": {},
        "selected_questions": prefs_store.question_ids(prefs),
        "question_ids_list": QUESTION_IDS,
        "q_texts": {q.id: q.text for q in QUESTIONS.values()},
        "persona_count_default": default_n,
        "persona_count_max": user_max,
        "creative_kind": prefs_store.creative_kind(prefs),
        "swap_debias": True,
    })


@router.post("/ab/evaluate", response_class=HTMLResponse)
async def ab_evaluate_page(
    request: Request,
    product_description: str = Form(...),
    campaign_objective: str = Form(...),
    age_min: int = Form(...),
    age_max: int = Form(...),
    location: str = Form(...),
    interests: str = Form(""),
    pain_points: str = Form(""),
    category_familiarity: str = Form("casual"),
    gender_constraint: Optional[str] = Form(None),
    price_sensitivity: Optional[str] = Form(None),
    brand_familiarity: Optional[str] = Form(None),
    persona_count: int = Form(PERSONA_COUNT),
    creative_kind: str = Form("image"),
    label_a: str = Form("Creative A"),
    label_b: str = Form("Creative B"),
    swap_debias: Optional[str] = Form(None),
    image_a: UploadFile = File(...),
    image_b: UploadFile = File(...),
):
    tpl = _templates(request)
    form = await request.form()
    qids: list[str] = []
    for q in form.getlist("question_ids"):
        qids.extend(s.strip() for s in str(q).split(",") if s.strip())
    use_swap = str(swap_debias or "").lower() in ("1", "true", "on", "yes")
    clean_label_a = (label_a or "Creative A").strip()[:80] or "Creative A"
    clean_label_b = (label_b or "Creative B").strip()[:80] or "Creative B"
    brief_data = {
        "product_description": product_description, "campaign_objective": campaign_objective,
        "age_min": age_min, "age_max": age_max, "location": location,
        "interests": interests, "pain_points": pain_points,
        "category_familiarity": category_familiarity,
        "gender_constraint": gender_constraint or None,
        "price_sensitivity": price_sensitivity or None,
        "brand_familiarity": brand_familiarity or None,
    }
    keep = dict(
        brief_data, persona_count=persona_count, creative_kind=creative_kind,
        label_a=clean_label_a, label_b=clean_label_b,
    )

    scope_key, user_id, cloud_user = _scope(request)
    cloud = is_cloud_mode()
    user_max = cloud_user.max_personas if cloud_user else MAX_PERSONAS

    errors = _field_errors(brief_data)
    try:
        kind = normalize_kind(creative_kind)
    except ValueError:
        kind = "image"
        errors["creative_kind"] = "Pick a supported creative type."
    if not (1 <= persona_count <= MAX_PERSONAS):
        errors["persona_count"] = f"Panel size must be between 1 and {MAX_PERSONAS}."
    elif cloud_user and persona_count > user_max:
        errors["persona_count"] = (
            f"Free accounts support up to {user_max} personas. Upgrade to Pro for panels up to {MAX_PERSONAS}."
        )
    if not qids:
        errors["question_ids"] = "Select at least one question."
    else:
        try:
            select_questions(qids)
        except BriefInvalid as e:
            errors["question_ids"] = str(e)
    if errors:
        return _render_ab_form_error(
            request, 422, "Fix the highlighted fields and resubmit.",
            errors, keep, qids, kind, use_swap,
        )

    try:
        await _db_call(prefs_store.save_prefs, prefs_store.snapshot(keep, persona_count, qids), user_id=user_id)
    except Exception:
        pass

    active = ACTIVE.current(scope_key)
    if active is not None:
        return RedirectResponse(url=f"/runs/{active.evaluation_id}/live?busy=1", status_code=303)

    raw_a = await image_a.read(MAX_IMAGE_BYTES + 2)
    raw_b = await image_b.read(MAX_IMAGE_BYTES + 2)
    img_errors: dict[str, str] = {}
    content_a = mime_a = content_b = mime_b = None
    try:
        content_a, mime_a, _ = verify_image(
            raw_a, image_a.filename or "creative-a", image_a.content_type or "application/octet-stream"
        )
    except Exception as e:
        img_errors["image_a"] = str(e)
    try:
        content_b, mime_b, _ = verify_image(
            raw_b, image_b.filename or "creative-b", image_b.content_type or "application/octet-stream"
        )
    except Exception as e:
        img_errors["image_b"] = str(e)
    if img_errors:
        return _render_ab_form_error(
            request, 422, "Both creatives must be valid PNG or JPEG images.",
            img_errors, keep, qids, kind, use_swap,
        )

    eid = new_ab_run_id()
    client = getattr(request.app.state, "llm_client", None)
    thumb_px = LARGE_THUMB_MAX_PX if kind in ("banner", "design") else THUMB_MAX_PX

    if cloud and cloud_user is not None:
        if ACTIVE.is_globally_busy(scope_key):
            return _render_ab_form_error(
                request, 503,
                "AdTestPro Cloud is at peak capacity right now. Please retry in a moment.",
                {}, keep, qids, kind, use_swap,
            )
        cost = ab_test_cost(persona_count, use_swap)
        try:
            await credits_client.reserve_credits(cloud_user.uid, eid, "ab_test", cost)
        except CreditReserveError as e:
            status = 402 if e.code == "insufficient_credits" else (403 if e.code == "email_unverified" else 503)
            return _render_ab_form_error(
                request, status, e.message, {}, keep, qids, kind, use_swap, billing_error=e.code
            )

        if not ACTIVE.claim(eid, kind=kind, panel_size=persona_count, questions=len(qids), scope_key=scope_key):
            await credits_client.refund_credits(cloud_user.uid, eid)
            current = ACTIVE.current(scope_key)
            target = f"/runs/{current.evaluation_id}/live?busy=1" if current else "/ab"
            return RedirectResponse(url=target, status_code=303)

        uid = cloud_user.uid

        async def _run_cloud_ab() -> None:
            try:
                result = await run_ab_pipeline(
                    brief_data=brief_data,
                    image_a=content_a, filename_a=image_a.filename or "creative-a", content_type_a=mime_a,
                    image_b=content_b, filename_b=image_b.filename or "creative-b", content_type_b=mime_b,
                    question_ids=qids,
                    label_a=clean_label_a, label_b=clean_label_b,
                    swap_debias=use_swap,
                    client=client, persona_count=persona_count, kind=kind,
                    evaluation_id=eid, progress=ACTIVE.progress_callback(scope_key),
                )
                if result.status in REFUNDABLE_STATUSES:
                    refunded = await credits_client.refund_credits(uid, eid)
                    ACTIVE.record_failure(
                        eid,
                        "A/B test provider failed to complete this run.",
                        refunded=refunded,
                        scope_key=scope_key,
                    )
                    return
                thumb_a = _thumbnail_uri(content_a, mime_a, thumb_px)
                thumb_b = _thumbnail_uri(content_b, mime_b, thumb_px)
                recorded = await asyncio.to_thread(runs_store.record_ab, result, thumb_a, thumb_b, user_id=uid)
                if recorded is None:
                    refunded = await credits_client.refund_credits(uid, eid)
                    ACTIVE.record_failure(
                        eid,
                        "Could not save A/B test report.",
                        refunded=refunded,
                        scope_key=scope_key,
                    )
                    return
                await credits_client.settle_credits(uid, eid)
            except asyncio.CancelledError:
                try:
                    refunded = await asyncio.shield(credits_client.refund_credits(uid, eid))
                except Exception:
                    refunded = False
                ACTIVE.record_failure(
                    eid,
                    "A/B evaluation was interrupted by a server restart.",
                    refunded=refunded,
                    scope_key=scope_key,
                )
                raise
            except Exception:
                refunded = await credits_client.refund_credits(uid, eid)
                ACTIVE.record_failure(
                    eid,
                    "A/B evaluation failed unexpectedly. Check inputs and retry.",
                    refunded=refunded,
                    scope_key=scope_key,
                )
            finally:
                ACTIVE.finish(eid, scope_key=scope_key)

        task = asyncio.create_task(_run_cloud_ab())
        _track_background_task(task)
        return RedirectResponse(url=f"/runs/{eid}/live", status_code=303)

    if not ACTIVE.claim(eid, kind=kind, panel_size=persona_count, questions=len(qids)):
        current = ACTIVE.current()
        target = f"/runs/{current.evaluation_id}/live?busy=1" if current else "/ab"
        return RedirectResponse(url=target, status_code=303)

    async def _run_tracked() -> tuple[ABTestResult, Optional[str], Optional[str], Optional[str]]:
        try:
            result = await run_ab_pipeline(
                brief_data=brief_data,
                image_a=content_a, filename_a=image_a.filename or "creative-a", content_type_a=mime_a,
                image_b=content_b, filename_b=image_b.filename or "creative-b", content_type_b=mime_b,
                question_ids=qids,
                label_a=clean_label_a, label_b=clean_label_b,
                swap_debias=use_swap,
                client=client, persona_count=persona_count, kind=kind,
                evaluation_id=eid, progress=ACTIVE.update,
            )
            thumb_a = _thumbnail_uri(content_a, mime_a, thumb_px)
            thumb_b = _thumbnail_uri(content_b, mime_b, thumb_px)
            return result, thumb_a, thumb_b, runs_store.record_ab(result, thumb_a, thumb_b)
        finally:
            ACTIVE.finish(eid)

    task = asyncio.create_task(_run_tracked())
    task.add_done_callback(consume_task_error)
    try:
        result, thumb_a, thumb_b, recorded = await asyncio.shield(task)
    except Exception:
        return _render(request, "ab_results.html", {
            "error": "A/B evaluation failed. Check inputs and retry.",
            "result": None, "ready": _readiness(request)[0],
            "nav": "ab", "form_values": keep,
        }, status_code=502)

    ctx = {
        "error": None, "ready": _readiness(request)[0], "nav": "ab",
        **_ab_results_ctx(
            result, qids, thumb_a, thumb_b, persona_count,
            pdf_available=(recorded is not None and engine_available()),
        ),
    }
    return _render(request, "ab_results.html", ctx)


# ---------------------------------------------------------------- settings

def _settings_ctx(request: Request, *, saved: bool = False,
                  probe_result: Optional[tuple] = None,
                  submit_error: Optional[str] = None,
                  field_errors: Optional[dict] = None,
                  values: Optional[dict] = None,
                  selected: Optional[list] = None,
                  pool_warning: Optional[str] = None,
                  revealed_key_id: Optional[str] = None,
                  key_form: Optional[dict] = None,
                  editing_key_id: Optional[str] = None,
                  edit_form: Optional[dict] = None) -> dict:
    from app.core.settings import (  # local: avoid import churn
        SUPPORTED_POOL_MODELS, VENDOR_NAMES, keyring_available, keyring_disabled, mask_key,
    )

    ready, missing = _readiness(request)
    cur = getattr(request.app.state, "provider_settings", None) or ProviderSettings()
    pool = cur.effective_pool()
    if values is None:
        values = {
            "model": cur.model,
            "image_model": cur.image_model,
            "timeout_s": "" if cur.timeout_s is None else str(cur.timeout_s).rstrip("0").rstrip("."),
        }
    if selected is None:
        selected = pool
    active = cur.active_key()
    active_id = active.id if active else ""
    rows = [{
        "id": k.id, "label": k.label or "(unnamed)", "masked": mask_key(k.key),
        "base_url": k.base_url, "endpoint": resolve_base_url(k.base_url),
        "active": k.id == active_id,
        "has_secret": bool(k.key.strip()), "source": k.secret_source,
    } for k in cur.keys]
    revealed_value = ""
    if revealed_key_id:
        revealed_value = next((k.key for k in cur.keys if k.id == revealed_key_id), "")
    explicit_model = str(values.get("model", "") or "").strip()
    effective_primary = (
        explicit_model
        or os.getenv("ADTESTPRO_MODEL", "").strip()
        or DEFAULT_MODEL
    )
    return {
        "ready": ready, "ready_missing": missing, "nav": "settings",
        "saved": saved, "probe_result": probe_result,
        "submit_error": submit_error, "field_errors": field_errors or {},
        "values": values, "key_rows": rows, "active_key_id": active_id,
        "revealed_key_id": revealed_key_id or "", "revealed_key_value": revealed_value,
        "key_form": key_form or {},
        "editing_key_id": editing_key_id or "", "edit_form": edit_form or {},
        "keyring_available": keyring_available(),
        "keyring_disabled": keyring_disabled(),
        "keyring_enabled": cur.keyring_enabled,
        "supported_pool_models": SUPPORTED_POOL_MODELS, "vendor_names": VENDOR_NAMES,
        "selected_pool_models": selected, "pool_warning": pool_warning,
        "provider_warnings": mismatch_warnings(cur),
        "default_base_url": DEFAULT_BASE_URL, "default_model": DEFAULT_MODEL,
        "effective_primary_model": effective_primary,
        "explicit_primary_model": explicit_model,
    }


def _merge_pool(checked: list[str]) -> tuple[str, Optional[str]]:
    """Dedup checkbox ids into a stored pool string, with a diversity warning."""
    from app.core.settings import pool_vendors  # local: avoid import churn

    seen: list[str] = []
    for raw in checked:
        mid = raw.strip()
        if mid and mid not in seen:
            seen.append(mid)
    vendors = pool_vendors(seen)
    warning = None
    if len(seen) >= 2 and len(vendors) == 1:
        name = seen[0].split("/")[0]
        warning = (f"Single-vendor pool ({name}): every persona is still judged inside one "
                   f"model family. Add a model from another vendor to hedge family bias.")
    elif len(seen) == 1:
        warning = ("Single-model pool: judgments carry that model's full bias. "
                   "Check at least one more box to debias.")
    return ", ".join(seen), warning


def _persist(request: Request, settings: ProviderSettings) -> None:
    save_settings(settings)
    apply_settings(settings)
    request.app.state.provider_settings = settings


def _handle_key_action(request: Request, tpl, cur: ProviderSettings, action: str,
                       key_id: str, key_label: str, key_value: str, key_base_url: str,
                       edit_label: str = "", edit_value: str = "", edit_base_url: str = ""):
    """Add / edit / activate / delete / reveal a stored key. Never stores from .env."""
    if action == "reveal_key":
        return tpl.TemplateResponse(request, "settings.html",
                                    _settings_ctx(request, revealed_key_id=key_id))
    if action == "edit_key":
        if not any(k.id == key_id for k in cur.keys):
            return tpl.TemplateResponse(request, "settings.html",
                                        _settings_ctx(request, submit_error="That key no longer exists."),
                                        status_code=422)
        return tpl.TemplateResponse(request, "settings.html",
                                    _settings_ctx(request, editing_key_id=key_id))
    if action == "add_key":
        label, value, base = key_label.strip(), key_value.strip(), key_base_url.strip()
        errs: dict[str, str] = {}
        if not label:
            errs["key_label"] = "Label is required."
        elif any(k.label.strip() == label for k in cur.keys):
            errs["key_label"] = "That label is already used."
        if not value:
            errs["key_value"] = "API key is required."
        elif key_looks_wrong(value):
            errs["key_value"] = key_looks_wrong(value)
        url_problem = base_url_error(base)
        if url_problem:
            errs["key_base_url"] = url_problem
        if errs:
            return tpl.TemplateResponse(request, "settings.html",
                                        _settings_ctx(request, submit_error="Fix the highlighted fields.",
                                                      field_errors=errs,
                                                      key_form={"label": label, "base_url": base}),
                                        status_code=422)
        new_key = ApiKey(id=new_key_id(), label=label, key=value, base_url=base)
        new = replace(cur, keys=[*cur.keys, new_key],
                      active_key_id=cur.active_key_id or new_key.id)
        _persist(request, new)
        return tpl.TemplateResponse(request, "settings.html", _settings_ctx(request, saved=True))
    if not any(k.id == key_id for k in cur.keys):
        return tpl.TemplateResponse(request, "settings.html",
                                    _settings_ctx(request, submit_error="That key no longer exists."),
                                    status_code=422)
    if action == "activate_key":
        new = replace(cur, active_key_id=key_id)
    elif action == "update_key":
        label = edit_label.strip()
        errs = {}
        if not label:
            errs["edit_label"] = "Label is required."
        elif any(k.label.strip() == label for k in cur.keys if k.id != key_id):
            errs["edit_label"] = "That label is already used."
        if edit_value.strip() and key_looks_wrong(edit_value):
            errs["edit_value"] = key_looks_wrong(edit_value)
        url_problem = base_url_error(edit_base_url)
        if url_problem:
            errs["edit_base_url"] = url_problem
        if errs:
            return tpl.TemplateResponse(request, "settings.html",
                                        _settings_ctx(request, submit_error="Fix the highlighted fields.",
                                                      field_errors=errs, editing_key_id=key_id,
                                                      edit_form={"key_id": key_id, "label": label,
                                                                 "base_url": edit_base_url}),
                                        status_code=422)
        keys = []
        for k in cur.keys:
            if k.id == key_id:
                keys.append(replace(k, label=label, key=edit_value.strip() or k.key,
                                    base_url=edit_base_url.strip(),
                                    secret_source="keyring" if k.secret_source == "keyring"
                                    and not edit_value.strip() else "file"))
            else:
                keys.append(k)
        new = replace(cur, keys=keys)
    else:  # delete_key
        keys = [k for k in cur.keys if k.id != key_id]
        active = (cur.active_key_id if any(k.id == cur.active_key_id for k in keys)
                  else (keys[0].id if keys else ""))
        new = replace(cur, keys=keys, active_key_id=active)
    _persist(request, new)
    return tpl.TemplateResponse(request, "settings.html", _settings_ctx(request, saved=True))


@router.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    if is_cloud_mode():
        return PlainTextResponse("Not found.", status_code=404)
    return _render(request, "settings.html", _settings_ctx(request))


@router.post("/settings", response_class=HTMLResponse)
async def save_settings_page(
    request: Request,
    action: str = Form("save"),
    model: str = Form(""),
    set_primary_model: str = Form(""),
    image_model: str = Form(""),
    timeout_s: str = Form(""),
    key_id: str = Form(""),
    key_label: str = Form(""),
    key_value: str = Form(""),
    key_base_url: str = Form(""),
    edit_label: str = Form(""),
    edit_value: str = Form(""),
    edit_base_url: str = Form(""),
):
    if is_cloud_mode():
        return PlainTextResponse("Not found.", status_code=404)
    tpl = _templates(request)
    cur = getattr(request.app.state, "provider_settings", None) or ProviderSettings()
    form = await request.form()

    if action == "set_storage":
        new = replace(cur, keyring_enabled="keyring_enabled" in form)
        _persist(request, new)
        return tpl.TemplateResponse(request, "settings.html", _settings_ctx(request, saved=True))

    if action in ("add_key", "activate_key", "delete_key", "reveal_key",
                  "edit_key", "update_key"):
        return _handle_key_action(request, tpl, cur, action, key_id, key_label,
                                  key_value, key_base_url,
                                  edit_label, edit_value, edit_base_url)

    checked = [str(v).strip() for v in form.getlist("pool_models") if str(v).strip()]
    merged, pool_warning = _merge_pool(checked)
    errs: dict[str, str] = {}
    chosen_model = model.strip()
    if set_primary_model.strip():
        from app.core.settings import SUPPORTED_POOL_MODELS

        allowed_ids = {m["id"] for m in SUPPORTED_POOL_MODELS}
        candidate = set_primary_model.strip()
        if candidate not in allowed_ids:
            errs["model"] = "Unknown scoring-pool model."
        else:
            chosen_model = candidate
    timeout: Optional[float] = None
    if timeout_s.strip():
        try:
            timeout = float(timeout_s.strip())
        except ValueError:
            errs["timeout_s"] = "Timeout must be a number of seconds."
    new = replace(cur, model=chosen_model, models=merged, image_model=image_model.strip(),
                  timeout_s=None if "timeout_s" in errs else timeout)
    errs.update(new.validate())
    values = {"model": chosen_model, "image_model": image_model, "timeout_s": timeout_s}
    selected = checked
    if errs:
        return tpl.TemplateResponse(request, "settings.html",
                                    _settings_ctx(request, submit_error="Fix the highlighted fields.",
                                                  field_errors=errs, values=values,
                                                  selected=selected, pool_warning=pool_warning),
                                    status_code=422)
    if action == "test":
        active = cur.active_key()
        if not active or not active.key.strip():
            return tpl.TemplateResponse(request, "settings.html",
                                        _settings_ctx(request, submit_error="No key to test.",
                                                      field_errors={"keys": "Add and activate a key first."},
                                                      values=values, selected=selected,
                                                      pool_warning=pool_warning),
                                        status_code=422)
        ok, msg = probe_connection(active.key, active.base_url, 10.0,
                                   new.effective_model())
        return tpl.TemplateResponse(request, "settings.html",
                                    _settings_ctx(request, probe_result=(ok, msg), values=values,
                                                  selected=selected, pool_warning=pool_warning))
    _persist(request, new)
    return tpl.TemplateResponse(request, "settings.html",
                                _settings_ctx(request, saved=True, pool_warning=pool_warning))


# ---------------------------------------------------------------- run history

@router.get("/runs", response_class=HTMLResponse)
async def runs_page(request: Request):
    scope_key, user_id, _ = _scope(request)
    ready, missing = _readiness(request)
    try:
        rows = await _db_call(runs_store.list_runs, user_id=user_id)
        db_error = None
    except Exception as e:
        rows, db_error = [], f"Run history unavailable ({type(e).__name__})."
    return _render(request, "runs.html", {
        "ready": ready, "ready_missing": missing, "nav": "runs",
        "rows": rows, "db_error": db_error, "q_labels": QUESTION_LABELS,
        "status_labels": {k: v[0] for k, v in STATUS_LABELS.items()},
        "pdf_available": engine_available(), "active": ACTIVE.current(scope_key),
    })


@router.get("/runs/{evaluation_id}", response_class=HTMLResponse)
async def run_detail_page(request: Request, evaluation_id: str):
    scope_key, user_id, _ = _scope(request)
    ready, missing = _readiness(request)
    active = ACTIVE.current(scope_key)
    if active is not None and active.evaluation_id == evaluation_id:
        return RedirectResponse(url=f"/runs/{evaluation_id}/live", status_code=303)
    base = {"ready": ready, "ready_missing": missing, "nav": "runs"}
    try:
        row = await _db_call(runs_store.get_run, evaluation_id, user_id=user_id)
        if row.get("run_type") == "ab_test":
            ab_result = ABTestResult.model_validate(row["result"])
            ctx = {
                **base, "error": None,
                **_ab_results_ctx(
                    ab_result, row["question_ids"], row.get("thumb_uri"), row.get("thumb_uri_b"),
                    pdf_available=engine_available(),
                ),
            }
            return _render(request, "ab_results.html", ctx)
        result = EvaluationResult.model_validate(row["result"])
    except (RunRecordError, ValidationError):
        return _render(request, "results.html",
                       {**base, "error": "Run not found or stored in an older format.",
                        "result": None}, status_code=404)
    ctx = {**base, "error": None,
           **_results_ctx(result, row["question_ids"], row["thumb_uri"],
                          pdf_available=engine_available())}
    return _render(request, "results.html", ctx)


@router.get("/runs/{evaluation_id}/live", response_class=HTMLResponse)
async def run_live_page(request: Request, evaluation_id: str):
    """Live view for the user's in-flight run; finished runs go to the report."""
    scope_key, user_id, _ = _scope(request)
    ready, missing = _readiness(request)
    is_ab = evaluation_id.startswith("ab-")
    nav_tab = "ab" if is_ab else "evaluate"
    active = ACTIVE.current(scope_key)
    if active is not None and active.evaluation_id == evaluation_id:
        return _render(request, "live.html", {
            "ready": ready, "ready_missing": missing, "nav": nav_tab, "is_ab": is_ab,
            "evaluation_id": evaluation_id, "status": active.status(),
            "busy": request.query_params.get("busy") == "1",
            "kind_label": KIND_LABELS.get(active.kind, "Image ad"),
        })
    failed = ACTIVE.get_failure(evaluation_id, scope_key=scope_key)
    if failed is not None:
        msg = failed["error"]
        if failed.get("refunded"):
            msg += " Your credits were automatically refunded."
        return _render(request, "ab_results.html" if is_ab else "results.html", {
            "error_title": "Evaluation failed",
            "error": msg,
            "result": None, "ready": ready, "nav": nav_tab,
        }, status_code=502)
    try:
        await _db_call(runs_store.get_run, evaluation_id, user_id=user_id)
    except RunRecordError:
        return _render(request, "ab_results.html" if is_ab else "results.html", {
            "error_title": "Run unavailable",
            "error": (
                "This run was interrupted, expired, or was never stored. "
                + ("Start a new A/B test from the A/B test page." if is_ab
                   else "Start a new evaluation from the Flash poll page.")
            ),
            "result": None, "ready": ready, "nav": nav_tab}, status_code=404)
    return RedirectResponse(url=f"/runs/{evaluation_id}", status_code=303)


@router.get("/runs/{evaluation_id}/status")
async def run_status(request: Request, evaluation_id: str):
    """JSON the live page polls. Reads the registry first, then failures, then the run store."""
    scope_key, user_id, _ = _scope(request)
    active = ACTIVE.current(scope_key)
    if active is not None and active.evaluation_id == evaluation_id:
        return active.status()
    failed = ACTIVE.get_failure(evaluation_id, scope_key=scope_key)
    if failed is not None:
        return {
            "state": "failed",
            "evaluation_id": evaluation_id,
            "stage_label": "Run failed",
            "error": failed["error"],
            "refunded": bool(failed.get("refunded", False)),
            "percent": 0,
            "redirect_url": "",
        }
    try:
        await _db_call(runs_store.get_run, evaluation_id, user_id=user_id)
    except RunRecordError:
        return {"state": "unknown", "evaluation_id": evaluation_id,
                "stage_label": "Interrupted or expired", "percent": 0,
                "redirect_url": ""}
    return {"state": "done", "evaluation_id": evaluation_id,
            "stage_label": "Done", "percent": 100,
            "redirect_url": f"/runs/{evaluation_id}"}


@router.get("/runs/{evaluation_id}/report.pdf")
async def run_report_pdf(request: Request, evaluation_id: str):
    """Downloadable PDF of a stored run, rendered from the same view as the page."""
    _, user_id, cloud_user = _scope(request)
    tpl = _templates(request)
    if not engine_available():
        return Response("PDF export is unavailable: WeasyPrint is not installed.",
                        status_code=503, media_type="text/plain")
    show_watermark = (not cloud_user.is_pro) if cloud_user is not None else watermark_enabled()
    try:
        row = await _db_call(runs_store.get_run, evaluation_id, user_id=user_id)
        if row.get("run_type") == "ab_test":
            ab_result = ABTestResult.model_validate(row["result"])
            ctx = _ab_results_ctx(
                ab_result, row["question_ids"], row.get("thumb_uri"), row.get("thumb_uri_b"),
                pdf_available=True,
            )
            ctx["for_pdf"] = True
            ctx["app_css"] = _app_css()
            ctx["logo_uri"] = _asset_data_uri("logo.svg")
            ctx["watermark_uri"] = watermark_data_uri() if show_watermark else ""
            html = tpl.env.get_template("ab_report_pdf.html").render(**ctx)
            pdf = await _render_pdf_async(html)
            return Response(
                content=pdf, media_type="application/pdf",
                headers={"Content-Disposition": f'inline; filename="adtestpro-{evaluation_id}.pdf"'})
        result = EvaluationResult.model_validate(row["result"])
    except (RunRecordError, ValidationError):
        return Response("Run not found.", status_code=404, media_type="text/plain")
    ctx = _results_ctx(result, row["question_ids"], row["thumb_uri"], pdf_available=True)
    ctx["for_pdf"] = True
    ctx["app_css"] = _app_css()
    ctx["logo_uri"] = _asset_data_uri("logo.svg")
    ctx["watermark_uri"] = watermark_data_uri() if show_watermark else ""
    html = tpl.env.get_template("report_pdf.html").render(**ctx)
    pdf = await _render_pdf_async(html)  # no base URL: assets are inlined, Host cannot steer fetches
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="adtestpro-{evaluation_id}.pdf"'})
