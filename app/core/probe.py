"""Bounded diagnostic persona probe: grounded, non-sycophantic, never mutates scores."""

from __future__ import annotations

import json
import os
from typing import Any, Optional

from app.core import llm
from app.core.models import (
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
