"""Bounded diagnostic persona probe: grounded, non-sycophantic, never mutates scores."""

from __future__ import annotations

import json
import os
from typing import Any, Optional

from app.core import llm
from app.core.models import (
    ABTestResult,
    EvaluationResult,
    PROMPT_VERSIONS,
    ProbeReply,
    ProbeTurn,
)
from app.core.pipeline import load_prompt
from app.core.settings import DEFAULT_MODEL


class PersonaNotFound(LookupError):
    """Requested persona_id does not exist in the stored evaluation run."""


def find_persona(result: EvaluationResult, persona_id: str):
    """Locate one persona and its frozen answers inside a stored run."""
    personas = result.personas.personas if result.personas else []
    persona = next((p for p in personas if p.id == persona_id), None)
    if persona is None:
        raise PersonaNotFound(f"unknown persona_id: {persona_id}")
    resp = next((r for r in result.responses if r.persona_id == persona_id), None)
    return persona, (resp.answers if resp else [])


async def probe_persona(
    result: EvaluationResult,
    persona_id: str,
    message: str,
    history: list[ProbeTurn],
    *,
    client: Any = None,
) -> tuple[ProbeReply, str]:
    """Run one bounded probe turn pinned to the persona, extraction, and frozen answers."""
    persona, answers = find_persona(result, persona_id)
    extraction_json = result.extraction.model_dump_json() if result.extraction else "{}"
    answers_json = json.dumps([a.model_dump(mode="json") for a in answers])
    brief_json = result.brief.model_dump_json() if result.brief else "{}"

    transcript_lines = []
    for turn in history:
        who = "User" if turn.role == "user" else f"Persona ({persona.id})"
        transcript_lines.append(f"{who}: {turn.content}")
    transcript = "\n".join(transcript_lines) or "(no prior turns)"

    user_prompt = (
        "Brief context (reference only):\n"
        + brief_json
        + "\n\nPersona profile (stay in character):\n"
        + persona.model_dump_json()
        + "\n\nExtracted ad facts (only visible evidence; do not invent unseen details):\n"
        + extraction_json
        + "\n\nYour FROZEN ratings & explanations (do not revise these scores):\n"
        + answers_json
        + "\n\nPrior follow-up turns:\n"
        + llm.untrusted_block("probe_history", transcript)
        + "\n\nNew follow-up question from the user:\n"
        + llm.untrusted_block("user_probe", message)
    )

    use_model = os.getenv("ADTESTPRO_MODEL", "").strip() or (
        "injected-fake" if client is not None else DEFAULT_MODEL
    )
    reply = await llm.complete_structured(
        model_cls=ProbeReply,
        system=load_prompt("probe"),
        user=user_prompt,
        prompt_version=PROMPT_VERSIONS["probe"],
        stage="probe",
        client=client,
        model=use_model,
        temperature=0.2,
        max_tokens=500,
    )

    # Verify cited observation ids against the run's actual extraction.
    known_obs = {o.id for o in result.extraction.observations} if result.extraction else set()
    verified_ids: list[str] = []
    for eid in reply.cited_evidence_ids:
        if eid in known_obs and eid not in verified_ids:
            verified_ids.append(eid)
    if verified_ids != reply.cited_evidence_ids:
        reply = reply.model_copy(update={"cited_evidence_ids": verified_ids})
    return reply, use_model


def find_ab_persona(result: ABTestResult, persona_id: str):
    """Locate one persona, its frozen A & B answers, and pairwise choice in a stored A/B run."""
    personas = result.personas.personas if result.personas else []
    persona = next((p for p in personas if p.id == persona_id), None)
    if persona is None:
        raise PersonaNotFound(f"unknown persona_id: {persona_id}")
    resp_a = next((r for r in result.responses_a if r.persona_id == persona_id), None)
    resp_b = next((r for r in result.responses_b if r.persona_id == persona_id), None)
    pw = next((o for o in result.pairwise if o.persona_id == persona_id), None)
    return persona, (resp_a.answers if resp_a else []), (resp_b.answers if resp_b else []), pw


def _verify_ab_evidence_ids(
    raw_ids: list[str], valid_a: set[str], valid_b: set[str],
) -> list[str]:
    out: list[str] = []
    for raw in raw_ids:
        tok = str(raw).strip()
        if not tok:
            continue
        low = tok.lower()
        ref: Optional[str] = None
        if low.startswith("a:"):
            oid = tok.split(":", 1)[1].strip()
            if oid in valid_a:
                ref = f"A:{oid}"
        elif low.startswith("b:"):
            oid = tok.split(":", 1)[1].strip()
            if oid in valid_b:
                ref = f"B:{oid}"
        elif tok in valid_a and tok not in valid_b:
            ref = f"A:{tok}"
        elif tok in valid_b and tok not in valid_a:
            ref = f"B:{tok}"
        elif tok in valid_a and tok in valid_b:
            ref = tok
        if ref and ref not in out:
            out.append(ref)
    return out


async def probe_ab_persona(
    result: ABTestResult,
    persona_id: str,
    message: str,
    history: list[ProbeTurn],
    *,
    client: Any = None,
) -> tuple[ProbeReply, str]:
    """Run one bounded A/B probe turn pinned to both creatives, frozen scores, and pairwise choice."""
    persona, answers_a, answers_b, pw = find_ab_persona(result, persona_id)
    ext_a_json = result.extraction_a.model_dump_json() if result.extraction_a else "{}"
    ext_b_json = result.extraction_b.model_dump_json() if result.extraction_b else "{}"
    ans_a_json = json.dumps([a.model_dump(mode="json") for a in answers_a])
    ans_b_json = json.dumps([a.model_dump(mode="json") for a in answers_b])
    pw_json = pw.model_dump_json() if pw else "{}"
    brief_json = result.brief.model_dump_json() if result.brief else "{}"

    transcript_lines = []
    for turn in history:
        who = "User" if turn.role == "user" else f"Persona ({persona.id})"
        transcript_lines.append(f"{who}: {turn.content}")
    transcript = "\n".join(transcript_lines) or "(no prior turns)"

    user_prompt = (
        f"A/B test creatives: A = {result.label_a!r}, B = {result.label_b!r}\n"
        + "Brief context (reference only):\n"
        + brief_json
        + "\n\nPersona profile (stay in character):\n"
        + persona.model_dump_json()
        + f"\n\nCreative A ({result.label_a}) extracted facts (cite as A:<id>):\n"
        + ext_a_json
        + f"\n\nCreative B ({result.label_b}) extracted facts (cite as B:<id>):\n"
        + ext_b_json
        + "\n\nYour FROZEN Creative A ratings:\n"
        + ans_a_json
        + "\n\nYour FROZEN Creative B ratings:\n"
        + ans_b_json
        + "\n\nYour FROZEN head-to-head pairwise choice:\n"
        + pw_json
        + "\n\nPrior follow-up turns:\n"
        + llm.untrusted_block("probe_history", transcript)
        + "\n\nNew follow-up question from the user:\n"
        + llm.untrusted_block("user_probe", message)
    )

    use_model = os.getenv("ADTESTPRO_MODEL", "").strip() or (
        "injected-fake" if client is not None else DEFAULT_MODEL
    )
    reply = await llm.complete_structured(
        model_cls=ProbeReply,
        system=load_prompt("probe_ab"),
        user=user_prompt,
        prompt_version=PROMPT_VERSIONS["probe_ab"],
        stage="probe_ab",
        client=client,
        model=use_model,
        temperature=0.2,
        max_tokens=500,
    )

    valid_a = {o.id for o in result.extraction_a.observations} if result.extraction_a else set()
    valid_b = {o.id for o in result.extraction_b.observations} if result.extraction_b else set()
    verified_ids = _verify_ab_evidence_ids(reply.cited_evidence_ids, valid_a, valid_b)
    if verified_ids != reply.cited_evidence_ids:
        reply = reply.model_copy(update={"cited_evidence_ids": verified_ids})
    return reply, use_model
