"""A1: one end-to-end endpoint. HTTP boundary only; no LLM logic here."""

from __future__ import annotations

import asyncio
import hashlib
import os
from typing import Optional

from fastapi import APIRouter, File, Form, Header, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.cloud.context import MAX_CLOUD_PROBE_TURNS_PER_RUN, current_cloud_user, is_cloud_mode

from app.core.active import ACTIVE, consume_task_error, new_ab_run_id, new_run_id
from app.core.ab_pipeline import run_ab_pipeline
from app.core.models import (
    ABTestResult,
    EvaluationResult,
    MAX_PROBE_TURNS,
    ProbeRequest,
    ProbeResponse,
)
from app.core.pipeline import (
    BriefInvalid,
    ImageInvalid,
    MAX_IMAGE_BYTES,
    MAX_PERSONAS,
    PERSONA_COUNT,
    normalize_kind,
    run_pipeline,
    select_questions,
)
from app.core.llm import LLMError
from app.core.probe import (
    PersonaNotFound,
    find_ab_persona,
    find_persona,
    probe_ab_persona,
    probe_persona,
)
from app.core import runs as runs_store
from app.core.runs import RunRecordError
from app.core.settings import ProviderSettings

router = APIRouter(prefix="/api", tags=["evaluations"])

# In-process dict (no DB table needed for short-lived idempotency replays).
# Capped because keys are client-supplied: unbounded growth is a memory DoS.
MAX_IDEMPOTENT_RESULTS = 100
_IDEMPOTENT_RESULTS: dict[str, dict] = {}


def _key(raw: Optional[str], body: bytes, fields: str) -> Optional[str]:
    if not raw:
        return None
    return hashlib.sha256(f"{raw}\n{fields}\n{len(body)}".encode()).hexdigest()


@router.post("/evaluations", response_model=EvaluationResult)
async def create_evaluation(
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
    question_ids: str = Form("attention,clarity,relevance"),
    persona_count: int = Form(PERSONA_COUNT),
    creative_kind: str = Form("image"),
    idempotency_key: Optional[str] = Form(None),
    image: UploadFile = File(...),
    x_idempotency_key: Optional[str] = Header(None),
):
    if is_cloud_mode():
        return JSONResponse(
            status_code=403,
            content={"detail": "Programmatic API is disabled in AdTestPro Cloud v1. Use the web interface."},
        )
    key_seed = x_idempotency_key or idempotency_key
    try:
        kind = normalize_kind(creative_kind)  # cheap check before buffering up to 15MB
    except ImageInvalid as e:
        return JSONResponse(status_code=422, content={"detail": f"invalid request: {e}"})
    content = await image.read(MAX_IMAGE_BYTES + 2)
    fields_sig = "|".join([product_description, campaign_objective, str(age_min), str(age_max),
                            location, interests, pain_points, category_familiarity,
                            question_ids or "", str(persona_count), kind])
    digest = _key(key_seed, content, fields_sig)
    if digest and digest in _IDEMPOTENT_RESULTS:
        return JSONResponse(content=_IDEMPOTENT_RESULTS[digest],
                            headers={"X-Idempotent-Replay": "true"})
    # Validate at the HTTP boundary: no LLM call on invalid input.
    brief_data = {
        "product_description": product_description, "campaign_objective": campaign_objective,
        "age_min": age_min, "age_max": age_max, "location": location,
        "interests": interests, "pain_points": pain_points,
        "category_familiarity": category_familiarity,
        "gender_constraint": gender_constraint or None,
        "price_sensitivity": price_sensitivity or None,
        "brand_familiarity": brand_familiarity or None,
    }
    try:
        qids = [q.strip() for q in (question_ids or "").split(",") if q.strip()]
        select_questions(qids)
        from app.core.pipeline import parse_brief  # boundary validation first
        parse_brief(brief_data)
    except (BriefInvalid, ValueError) as e:
        return JSONResponse(status_code=422, content={"detail": f"invalid request: {e}"})
    if not (1 <= persona_count <= MAX_PERSONAS):
        return JSONResponse(status_code=422,
                            content={"detail": f"persona_count must be between 1 and {MAX_PERSONAS}"})
    if len(content) > MAX_IMAGE_BYTES:
        return JSONResponse(status_code=422, content={"detail": "image over size limit"})

    def _busy(active) -> JSONResponse:
        return JSONResponse(status_code=409, content={
            "detail": "an evaluation is already running",
            "evaluation_id": active.evaluation_id,
            "status_url": f"/runs/{active.evaluation_id}/status",
        })

    active = ACTIVE.current()
    if active is not None:
        return _busy(active)
    eid = new_run_id()
    if not ACTIVE.claim(eid, kind=kind, panel_size=persona_count, questions=len(qids)):
        current = ACTIVE.current()
        if current is not None:
            return _busy(current)
        return JSONResponse(status_code=409, content={"detail": "another evaluation is starting"})

    client = getattr(request.app.state, "llm_client", None)

    async def _run_tracked() -> EvaluationResult:
        try:
            result = await run_pipeline(
                brief_data=brief_data, image=content,
                filename=image.filename or "upload",
                content_type=image.content_type or "application/octet-stream",
                question_ids=qids, client=client, persona_count=persona_count, kind=kind,
                evaluation_id=eid, progress=ACTIVE.update,
            )
            runs_store.record(result)  # API has no thumbnail; history detail notes it
            return result
        finally:
            ACTIVE.finish(eid)

    task = asyncio.create_task(_run_tracked())
    task.add_done_callback(consume_task_error)
    try:
        result = await asyncio.shield(task)
    except LLMError:
        # Safe error mapping: never expose keys, prompts, or stack traces outward.
        return JSONResponse(status_code=502, content={"detail": "evaluation provider unavailable"})
    body = result.model_dump(mode="json")
    if digest:
        _IDEMPOTENT_RESULTS[digest] = body
        while len(_IDEMPOTENT_RESULTS) > MAX_IDEMPOTENT_RESULTS:
            _IDEMPOTENT_RESULTS.pop(next(iter(_IDEMPOTENT_RESULTS)))
    return JSONResponse(content=body)


@router.post("/ab-tests", response_model=ABTestResult)
async def create_ab_test(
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
    question_ids: str = Form("attention,clarity,relevance,credibility,action_intent"),
    persona_count: int = Form(PERSONA_COUNT),
    creative_kind: str = Form("image"),
    label_a: str = Form("Creative A"),
    label_b: str = Form("Creative B"),
    swap_debias: bool = Form(True),
    idempotency_key: Optional[str] = Form(None),
    image_a: UploadFile = File(...),
    image_b: UploadFile = File(...),
    x_idempotency_key: Optional[str] = Header(None),
):
    """Run a literature-grounded within-subject synthetic A/B creative test."""
    if is_cloud_mode():
        return JSONResponse(
            status_code=403,
            content={"detail": "Programmatic API is disabled in AdTestPro Cloud v1. Use the web interface."},
        )
    key_seed = x_idempotency_key or idempotency_key
    try:
        kind = normalize_kind(creative_kind)
    except ImageInvalid as e:
        return JSONResponse(status_code=422, content={"detail": f"invalid request: {e}"})
    content_a = await image_a.read(MAX_IMAGE_BYTES + 2)
    content_b = await image_b.read(MAX_IMAGE_BYTES + 2)
    fields_sig = "|".join([
        "ab", product_description, campaign_objective, str(age_min), str(age_max),
        location, interests, pain_points, category_familiarity,
        question_ids or "", str(persona_count), kind, label_a, label_b, str(swap_debias),
    ])
    digest = _key(key_seed, content_a + content_b, fields_sig)
    if digest and digest in _IDEMPOTENT_RESULTS:
        return JSONResponse(content=_IDEMPOTENT_RESULTS[digest],
                            headers={"X-Idempotent-Replay": "true"})

    brief_data = {
        "product_description": product_description, "campaign_objective": campaign_objective,
        "age_min": age_min, "age_max": age_max, "location": location,
        "interests": interests, "pain_points": pain_points,
        "category_familiarity": category_familiarity,
        "gender_constraint": gender_constraint or None,
        "price_sensitivity": price_sensitivity or None,
        "brand_familiarity": brand_familiarity or None,
    }
    try:
        qids = [q.strip() for q in (question_ids or "").split(",") if q.strip()]
        select_questions(qids)
        from app.core.pipeline import parse_brief
        parse_brief(brief_data)
    except (BriefInvalid, ValueError) as e:
        return JSONResponse(status_code=422, content={"detail": f"invalid request: {e}"})
    if not (1 <= persona_count <= MAX_PERSONAS):
        return JSONResponse(status_code=422,
                            content={"detail": f"persona_count must be between 1 and {MAX_PERSONAS}"})
    if len(content_a) > MAX_IMAGE_BYTES or len(content_b) > MAX_IMAGE_BYTES:
        return JSONResponse(status_code=422, content={"detail": "image over size limit"})

    def _busy(active) -> JSONResponse:
        return JSONResponse(status_code=409, content={
            "detail": "an evaluation is already running",
            "evaluation_id": active.evaluation_id,
            "status_url": f"/runs/{active.evaluation_id}/status",
        })

    active = ACTIVE.current()
    if active is not None:
        return _busy(active)
    eid = new_ab_run_id()
    if not ACTIVE.claim(eid, kind=kind, panel_size=persona_count, questions=len(qids)):
        current = ACTIVE.current()
        if current is not None:
            return _busy(current)
        return JSONResponse(status_code=409, content={"detail": "another evaluation is starting"})

    client = getattr(request.app.state, "llm_client", None)

    async def _run_tracked() -> ABTestResult:
        try:
            result = await run_ab_pipeline(
                brief_data=brief_data,
                image_a=content_a, filename_a=image_a.filename or "creative-a",
                content_type_a=image_a.content_type or "application/octet-stream",
                image_b=content_b, filename_b=image_b.filename or "creative-b",
                content_type_b=image_b.content_type or "application/octet-stream",
                question_ids=qids,
                label_a=label_a, label_b=label_b,
                swap_debias=swap_debias,
                client=client, persona_count=persona_count, kind=kind,
                evaluation_id=eid, progress=ACTIVE.update,
            )
            runs_store.record_ab(result)
            return result
        finally:
            ACTIVE.finish(eid)

    task = asyncio.create_task(_run_tracked())
    task.add_done_callback(consume_task_error)
    try:
        result = await asyncio.shield(task)
    except LLMError:
        return JSONResponse(status_code=502, content={"detail": "evaluation provider unavailable"})
    body = result.model_dump(mode="json")
    if digest:
        _IDEMPOTENT_RESULTS[digest] = body
        while len(_IDEMPOTENT_RESULTS) > MAX_IDEMPOTENT_RESULTS:
            _IDEMPOTENT_RESULTS.pop(next(iter(_IDEMPOTENT_RESULTS)))
    return JSONResponse(content=body)


@router.post("/runs/{evaluation_id}/probe", response_model=ProbeResponse)
async def probe_run_persona(request: Request, evaluation_id: str, body: ProbeRequest):
    """Bounded, non-sycophantic follow-up with one persona from a stored run."""
    cloud = is_cloud_mode()
    cloud_user = current_cloud_user(request) if cloud else None
    if cloud:
        if cloud_user is None:
            return JSONResponse(status_code=403, content={"detail": "authentication required"})
        if not cloud_user.email_verified:
            return JSONResponse(
                status_code=403,
                content={"detail": "verify your email address before probing personas"},
            )

    prior_user_turns = sum(1 for t in body.history if t.role == "user")
    if prior_user_turns >= MAX_PROBE_TURNS:
        return JSONResponse(
            status_code=422,
            content={"detail": f"probe turn limit reached ({MAX_PROBE_TURNS} max)"},
        )
    try:
        row = (
            await asyncio.to_thread(runs_store.get_run, evaluation_id, user_id=cloud_user.uid)
            if cloud and cloud_user is not None
            else runs_store.get_run(evaluation_id)
        )
        is_ab = row.get("run_type") == "ab_test"
        result = (
            ABTestResult.model_validate(row["result"])
            if is_ab
            else EvaluationResult.model_validate(row["result"])
        )
    except (RunRecordError, ValidationError):
        return JSONResponse(status_code=404, content={"detail": "run not found"})
    try:
        if is_ab:
            find_ab_persona(result, body.persona_id)  # type: ignore[arg-type]
        else:
            find_persona(result, body.persona_id)  # type: ignore[arg-type]
    except PersonaNotFound:
        return JSONResponse(status_code=404, content={"detail": "persona not found"})

    client = getattr(request.app.state, "llm_client", None)
    if cloud:
        if client is None and not os.getenv("OPENAI_API_KEY", "").strip():
            return JSONResponse(
                status_code=503,
                content={"detail": "evaluation provider temporarily unavailable"},
            )
        from app.cloud import pg_runs

        if not await asyncio.to_thread(
            pg_runs.consume_probe_turn,
            cloud_user.uid,
            evaluation_id,
            max_turns=MAX_CLOUD_PROBE_TURNS_PER_RUN,
        ):
            return JSONResponse(
                status_code=429,
                content={
                    "detail": f"run probe limit reached ({MAX_CLOUD_PROBE_TURNS_PER_RUN} turns max per run)"
                },
            )
    else:
        settings = getattr(request.app.state, "provider_settings", None) or ProviderSettings()
        if client is None and not settings.is_configured:
            return JSONResponse(
                status_code=503,
                content={"detail": "provider not configured — add an API key in Settings"},
            )
    try:
        if is_ab:
            reply, used_model = await probe_ab_persona(
                result, body.persona_id, body.message, body.history, client=client  # type: ignore[arg-type]
            )
        else:
            reply, used_model = await probe_persona(
                result, body.persona_id, body.message, body.history, client=client  # type: ignore[arg-type]
            )
    except LLMError:
        return JSONResponse(status_code=502, content={"detail": "evaluation provider unavailable"})

    turn_num = prior_user_turns + 1
    return ProbeResponse(
        reply=reply.reply,
        cited_evidence_ids=reply.cited_evidence_ids,
        persona_driver=reply.persona_driver,
        stance_shift=reply.stance_shift,
        turn_number=turn_num,
        turns_remaining=MAX_PROBE_TURNS - turn_num,
        model=used_model,
    )
