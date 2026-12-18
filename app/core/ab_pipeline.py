"""Literature-grounded Synthetic A/B Test pipeline.

Protocol:
  Validate -> 1 shared coverage panel -> extract(A) & extract(B) concurrently
  -> Arm 1: Independent pointwise rubric scoring on A and B (same pool model per persona i)
  -> Arm 2: Blinded position-swapped pairwise comparison ((A,B) + (B,A), neutral Option 1/2)
  -> Pure-Python exact statistical validation (stats.py; ALL NUMBERS FROZEN)
  -> Comparative synthesis + critic (text only, cannot move numbers).

References:
  - Rieder et al. (ETH Zurich & Adobe Research), SimAB: persona-conditioned synthetic A/B testing
  - Zheng et al. (NeurIPS 2023) & Wang et al. (ACL 2023/24): position-swap debiasing
  - Tripathi et al. (COLM 2025): hybrid pointwise + pairwise reduces distractor flip rate
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import statistics
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from pydantic import ValidationError

from app.core import llm, stats as stats_mod
from app.core.llm import LLMError, untrusted_block
from app.core.media import ImageInvalid, banner_size_warning, normalize_kind, verify_creative
from app.core.models import (
    MAX_PERSONAS,
    PROMPT_VERSIONS,
    ABDimensionComparison,
    ABStats,
    ABSynthesisOutput,
    ABTestResult,
    ABWinner,
    AdExtraction,
    AudienceBrief,
    EvaluationTrace,
    MediaInfo,
    PairwisePassVote,
    PairwisePersonaOutcome,
    Persona,
    PersonaResponse,
    PersonaSet,
    ScoreSummary,
    SurveyQuestion,
)
from app.core.pipeline import (
    EXTRACT_PROMPTS,
    KIND_UNCERTAINTY,
    MIN_VALID_FRACTION,
    PERSONA_COUNT,
    VIEWING_CONTEXT,
    BriefInvalid,
    CriticVerdict,
    ExtractionInvalid,
    PersonaInvalid,
    _pipeline_timeout_s,
    aggregate,
    code_revision,
    collect_responses,
    estimate_cost_usd,
    extract_ad,
    generate_personas,
    load_prompt,
    parse_brief,
    prompt_hash,
    select_questions,
)
from app.core.settings import DEFAULT_MODEL

logger = logging.getLogger("adtestpro.ab_pipeline")

AB_TRANSITIONS: dict[Optional[str], set[str]] = {
    None: {"RECEIVED"},
    "RECEIVED": {"VALIDATED"},
    "VALIDATED": {"PERSONAS_READY"},
    "PERSONAS_READY": {"EXTRACTIONS_READY"},
    "EXTRACTIONS_READY": {"POINTWISE_READY"},
    "POINTWISE_READY": {"PAIRWISE_READY"},
    "PAIRWISE_READY": {"STATS_COMPUTED"},
    "STATS_COMPUTED": {"REVIEWED"},
    "REVIEWED": {"COMPLETE"},
}


def ab_transition(trace: EvaluationTrace, nxt: str) -> None:
    cur = trace.states[-1] if trace.states else None
    if nxt not in AB_TRANSITIONS.get(cur, set()):
        raise ValueError(f"invalid A/B transition {cur} -> {nxt}")
    trace.states.append(nxt)


# ---------------------------------------------------------------- pairwise blinded judge

def _map_choice(choice: str, opt1_is: ABWinner) -> ABWinner:
    if choice == "option_1":
        return opt1_is
    if choice == "option_2":
        return "B" if opt1_is == "A" else "A"
    return "tie"


def _map_evidence_ids(
    raw_ids: list[str], opt1_is: ABWinner, valid_a: set[str], valid_b: set[str],
) -> list[str]:
    """Translate blinded `opt1:o1` / `opt2:o2` refs into verified `A:o1` / `B:o2` refs."""
    opt2_is: ABWinner = "B" if opt1_is == "A" else "A"
    out: list[str] = []
    seen: set[str] = set()
    for raw in raw_ids:
        token = str(raw).strip()
        if not token:
            continue
        low = token.lower()
        side: Optional[str] = None
        oid = token
        if low.startswith("opt1:") or low.startswith("option_1:") or low.startswith("option1:"):
            side = opt1_is
            oid = token.split(":", 1)[1].strip()
        elif low.startswith("opt2:") or low.startswith("option_2:") or low.startswith("option2:"):
            side = opt2_is
            oid = token.split(":", 1)[1].strip()
        elif low.startswith("a:"):
            side = "A"
            oid = token.split(":", 1)[1].strip()
        elif low.startswith("b:"):
            side = "B"
            oid = token.split(":", 1)[1].strip()
        if side == "A" and oid in valid_a:
            ref = f"A:{oid}"
        elif side == "B" and oid in valid_b:
            ref = f"B:{oid}"
        elif side is None and oid in valid_a and oid not in valid_b:
            ref = f"A:{oid}"
        elif side is None and oid in valid_b and oid not in valid_a:
            ref = f"B:{oid}"
        else:
            continue
        if ref not in seen:
            seen.add(ref)
            out.append(ref)
    return out


async def _pairwise_pass(
    *,
    persona: Persona,
    opt1_extraction: AdExtraction,
    opt2_extraction: AdExtraction,
    opt1_is: ABWinner,
    valid_a: set[str],
    valid_b: set[str],
    model: Optional[str],
    context: str,
    stage: str,
    client,
    trace: Optional[EvaluationTrace],
) -> Optional[tuple[ABWinner, str, list[str], int]]:
    """Run one blinded Option 1 vs Option 2 comparison pass for a single persona."""
    user = (
        f"You are persona {persona.id} ({persona.segment}).\n"
        + (f"{context}\n" if context else "")
        + untrusted_block("persona_profile", persona.model_dump_json())
        + untrusted_block("option_1_extraction", opt1_extraction.model_dump_json())
        + untrusted_block("option_2_extraction", opt2_extraction.model_dump_json())
        + "\nChoose whether Option 1 or Option 2 works better for you (or tie if genuinely indistinguishable). "
        "Cite evidence ids with `opt1:` or `opt2:` prefixes."
    )
    try:
        vote = await llm.complete_structured(
            model_cls=PairwisePassVote,
            system=load_prompt("pairwise"),
            user=user,
            prompt_version=PROMPT_VERSIONS["pairwise"],
            stage=stage,
            trace=trace,
            client=client,
            temperature=0.2,
            max_tokens=600,
            model=model,
        )
    except LLMError as e:
        if trace is not None:
            trace.warnings.append(f"pairwise-{stage}: {persona.id} failed ({e})")
        return None
    mapped_choice = _map_choice(vote.choice, opt1_is)
    mapped_eids = _map_evidence_ids(vote.winning_evidence_ids, opt1_is, valid_a, valid_b)
    return (mapped_choice, vote.rationale.strip(), mapped_eids, vote.confidence)


async def collect_pairwise(
    *,
    persona_set: PersonaSet,
    extraction_a: AdExtraction,
    extraction_b: AdExtraction,
    swap_debias: bool = True,
    client=None,
    trace: Optional[EvaluationTrace] = None,
    context: str = "",
    on_done: Optional[Callable[[int, int], None]] = None,
) -> list[PairwisePersonaOutcome]:
    """Within-subject blinded pairwise choice with paired-model vendor debiasing.

    - Persona i uses pool[i % len(pool)] — identical to pointwise A and B scoring.
    - swap_debias=True: dual-pass (A,B) and (B,A). Order-flips become forced ties.
    - swap_debias=False: counterbalanced single-pass (SimAB mode: even=(A,B), odd=(B,A)).
    """
    pool = llm.model_pool(client)
    valid_a = {o.id for o in extraction_a.observations}
    valid_b = {o.id for o in extraction_b.observations}
    total = len(persona_set.personas)
    completed = 0

    async def run_one(i: int, persona: Persona) -> PairwisePersonaOutcome:
        nonlocal completed
        model = pool[i % len(pool)]
        if swap_debias:
            res_ab, res_ba = await asyncio.gather(
                _pairwise_pass(
                    persona=persona, opt1_extraction=extraction_a, opt2_extraction=extraction_b,
                    opt1_is="A", valid_a=valid_a, valid_b=valid_b, model=model, context=context,
                    stage="pairwise_ab", client=client, trace=trace,
                ),
                _pairwise_pass(
                    persona=persona, opt1_extraction=extraction_b, opt2_extraction=extraction_a,
                    opt1_is="B", valid_a=valid_a, valid_b=valid_b, model=model, context=context,
                    stage="pairwise_ba", client=client, trace=trace,
                ),
            )
            completed += 1
            if on_done is not None:
                on_done(completed, total)

            if res_ab is None and res_ba is None:
                return PairwisePersonaOutcome(
                    persona_id=persona.id, model=model,
                    pass_ab_choice=None, pass_ba_choice=None,
                    resolved_choice="tie", position_consistent=False,
                    rationale="Pairwise comparison unavailable for this persona.",
                    winning_evidence_ids=[], confidence=0,
                )
            if res_ab is None or res_ba is None:
                # One pass failed: mark order consistency unknown/false and resolve conservatively to tie.
                present = res_ab or res_ba
                assert present is not None
                return PairwisePersonaOutcome(
                    persona_id=persona.id, model=model,
                    pass_ab_choice=res_ab[0] if res_ab else None,
                    pass_ba_choice=res_ba[0] if res_ba else None,
                    resolved_choice="tie", position_consistent=False,
                    rationale=present[1],
                    winning_evidence_ids=present[2],
                    confidence=present[3],
                )
            ab_choice, ab_rat, ab_eids, ab_conf = res_ab
            ba_choice, ba_rat, ba_eids, ba_conf = res_ba
            merged_eids = list(dict.fromkeys(ab_eids + ba_eids))
            if ab_choice == ba_choice:
                return PairwisePersonaOutcome(
                    persona_id=persona.id, model=model,
                    pass_ab_choice=ab_choice, pass_ba_choice=ba_choice,
                    resolved_choice=ab_choice, position_consistent=True,
                    rationale=ab_rat,
                    winning_evidence_ids=merged_eids,
                    confidence=int(round((ab_conf + ba_conf) / 2.0)),
                )
            # Order flip detected -> Zheng et al. position-swap debiasing forces tie.
            return PairwisePersonaOutcome(
                persona_id=persona.id, model=model,
                pass_ab_choice=ab_choice, pass_ba_choice=ba_choice,
                resolved_choice="tie", position_consistent=False,
                rationale=(
                    f"Position-swapped passes disagreed (picked {ab_choice} when shown A first, "
                    f"{ba_choice} when shown B first) — resolved as tie. {ab_rat}"
                )[:2000],
                winning_evidence_ids=merged_eids,
                confidence=min(ab_conf, ba_conf),
            )

        # Counterbalanced single-pass mode (SimAB): even personas see (A,B), odd see (B,A).
        a_first = (i % 2 == 0)
        res = await _pairwise_pass(
            persona=persona,
            opt1_extraction=extraction_a if a_first else extraction_b,
            opt2_extraction=extraction_b if a_first else extraction_a,
            opt1_is="A" if a_first else "B",
            valid_a=valid_a, valid_b=valid_b, model=model, context=context,
            stage="pairwise_ab" if a_first else "pairwise_ba", client=client, trace=trace,
        )
        completed += 1
        if on_done is not None:
            on_done(completed, total)
        if res is None:
            return PairwisePersonaOutcome(
                persona_id=persona.id, model=model,
                resolved_choice="tie", position_consistent=True,
                rationale="Pairwise comparison unavailable for this persona.",
                winning_evidence_ids=[], confidence=0,
            )
        choice, rat, eids, conf = res
        return PairwisePersonaOutcome(
            persona_id=persona.id, model=model,
            pass_ab_choice=choice if a_first else None,
            pass_ba_choice=choice if not a_first else None,
            resolved_choice=choice,
            position_consistent=True,
            rationale=rat,
            winning_evidence_ids=eids,
            confidence=conf,
        )

    return list(await asyncio.gather(*[run_one(i, p) for i, p in enumerate(persona_set.personas)]))


# ---------------------------------------------------------------- deterministic A/B stats (pure Python)

def compute_ab_stats(
    *,
    evaluation_id: str,
    panel_size: int,
    responses_a: list[PersonaResponse],
    responses_b: list[PersonaResponse],
    pairwise: list[PairwisePersonaOutcome],
    question_ids: list[str],
) -> ABStats:
    """Compute all A/B statistical tests deterministically in Python before synthesis."""
    # 1. Head-to-head preference stats
    wins_a = sum(1 for o in pairwise if o.resolved_choice == "A")
    wins_b = sum(1 for o in pairwise if o.resolved_choice == "B")
    position_flipped_ties = sum(1 for o in pairwise if not o.position_consistent)
    true_ties = sum(1 for o in pairwise if o.resolved_choice == "tie" and o.position_consistent)
    decisive_n = wins_a + wins_b
    win_rate_b = round(wins_b / decisive_n, 4) if decisive_n else None
    ci_lo, ci_hi = stats_mod.wilson_ci(wins_b, decisive_n) if decisive_n else (None, None)
    sign_p = stats_mod.exact_sign_test(wins_a, wins_b)
    consistency = round((len(pairwise) - position_flipped_ties) / len(pairwise), 4) if pairwise else 1.0

    # Index ratings by (persona_id, question_id)
    ratings_a: dict[tuple[str, str], int] = {}
    ratings_b: dict[tuple[str, str], int] = {}
    for r in responses_a:
        for a in r.answers:
            if not a.not_enough_information and a.rating is not None:
                ratings_a[(r.persona_id, a.question_id)] = a.rating
    for r in responses_b:
        for a in r.answers:
            if not a.not_enough_information and a.rating is not None:
                ratings_b[(r.persona_id, a.question_id)] = a.rating
    all_pids = sorted({r.persona_id for r in responses_a} | {r.persona_id for r in responses_b})

    # 2. Per-dimension paired comparisons (delta = B - A)
    raw_rows: list[dict[str, Any]] = []
    raw_pvals: list[Optional[float]] = []
    for qid in question_ids:
        pairs = [
            (ratings_a[(pid, qid)], ratings_b[(pid, qid)])
            for pid in all_pids
            if (pid, qid) in ratings_a and (pid, qid) in ratings_b
        ]
        if not pairs:
            raw_rows.append({"qid": qid, "n": 0})
            raw_pvals.append(None)
            continue
        vals_a = [p[0] for p in pairs]
        vals_b = [p[1] for p in pairs]
        diffs = [b - a for a, b in pairs]
        mean_a = round(statistics.fmean(vals_a), 4)
        mean_b = round(statistics.fmean(vals_b), 4)
        mean_d = round(statistics.fmean(diffs), 4)
        d_lo, d_hi = stats_mod.paired_bootstrap_ci(diffs, seed=f"{evaluation_id}:{qid}")
        w_stat, p_val, r_rb = stats_mod.exact_wilcoxon_signed_rank(diffs)
        raw_rows.append({
            "qid": qid, "n": len(pairs),
            "mean_a": mean_a, "mean_b": mean_b, "mean_delta": mean_d,
            "ci_low": d_lo, "ci_high": d_hi,
            "wilcoxon_w": w_stat, "wilcoxon_p": p_val, "effect_size_r": r_rb,
        })
        raw_pvals.append(p_val)

    holm_pvals = stats_mod.holm_bonferroni(raw_pvals)
    per_dimension: list[ABDimensionComparison] = []
    holm_winners: list[str] = []
    for row, hp in zip(raw_rows, holm_pvals):
        if row["n"] == 0:
            per_dimension.append(ABDimensionComparison(question_id=row["qid"], n_paired=0))
            continue
        sig = hp is not None and hp < stats_mod.ALPHA
        md = row["mean_delta"]
        dim_winner: ABWinner = "B" if md > 0 else ("A" if md < 0 else "tie")
        if sig and dim_winner != "tie":
            holm_winners.append(dim_winner)
        per_dimension.append(ABDimensionComparison(
            question_id=row["qid"],
            n_paired=row["n"],
            mean_a=row["mean_a"],
            mean_b=row["mean_b"],
            mean_delta=md,
            ci_low=row["ci_low"],
            ci_high=row["ci_high"],
            wilcoxon_w=row["wilcoxon_w"],
            wilcoxon_p=row["wilcoxon_p"],
            holm_p=hp,
            effect_size_r=row["effect_size_r"],
            significant=sig,
            winner=dim_winner if abs(md) >= 0.05 else "tie",
        ))

    # 3. Composite within-subject paired delta (mean across commonly-rated rubrics per persona)
    comp_a_vals: list[float] = []
    comp_b_vals: list[float] = []
    comp_diffs: list[float] = []
    for pid in all_pids:
        common = [
            (ratings_a[(pid, qid)], ratings_b[(pid, qid)])
            for qid in question_ids
            if (pid, qid) in ratings_a and (pid, qid) in ratings_b
        ]
        if common:
            ma = statistics.fmean(a for a, _ in common)
            mb = statistics.fmean(b for _, b in common)
            comp_a_vals.append(ma)
            comp_b_vals.append(mb)
            comp_diffs.append(mb - ma)

    if comp_diffs:
        comp_mean_a: Optional[float] = round(statistics.fmean(comp_a_vals), 4)
        comp_mean_b: Optional[float] = round(statistics.fmean(comp_b_vals), 4)
        comp_delta: Optional[float] = round(statistics.fmean(comp_diffs), 4)
        comp_lo, comp_hi = stats_mod.paired_bootstrap_ci(comp_diffs, seed=f"{evaluation_id}:composite")
        _, comp_p, comp_r = stats_mod.exact_wilcoxon_signed_rank(comp_diffs)
    else:
        comp_mean_a = comp_mean_b = comp_delta = comp_lo = comp_hi = comp_p = comp_r = None

    # 4. Deterministic screening verdict
    verdict, winner, tier, low_power = stats_mod.compute_ab_verdict(
        panel_size=panel_size,
        wins_a=wins_a,
        wins_b=wins_b,
        sign_test_p=sign_p,
        position_consistency_rate=consistency,
        composite_delta=comp_delta,
        composite_wilcoxon_p=comp_p,
        any_holm_significant=bool(holm_winners),
        holm_winners=holm_winners,
    )

    return ABStats(
        panel_size=panel_size,
        wins_a=wins_a,
        wins_b=wins_b,
        true_ties=true_ties,
        position_flipped_ties=position_flipped_ties,
        decisive_n=decisive_n,
        win_rate_b=win_rate_b,
        win_rate_b_ci_low=ci_lo,
        win_rate_b_ci_high=ci_hi,
        sign_test_p=sign_p,
        position_consistency_rate=consistency,
        composite_mean_a=comp_mean_a,
        composite_mean_b=comp_mean_b,
        composite_delta=comp_delta,
        composite_ci_low=comp_lo,
        composite_ci_high=comp_hi,
        composite_wilcoxon_p=comp_p,
        composite_effect_r=comp_r,
        per_dimension=per_dimension,
        verdict=verdict,  # type: ignore[arg-type]
        winner=winner,  # type: ignore[arg-type]
        confidence_tier=tier,  # type: ignore[arg-type]
        low_power_warning=low_power,
    )


# ---------------------------------------------------------------- comparative synthesis + critic

def _coerce_str_list(raw: Any) -> list[str]:
    if isinstance(raw, str) and raw.strip():
        return [raw.strip()]
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
        elif isinstance(item, dict):
            txt = str(
                item.get("summary")
                or item.get("reason")
                or item.get("text")
                or item.get("action")
                or item.get("recommendation")
                or item.get("note")
                or item.get("description")
                or ""
            ).strip()
            if txt:
                out.append(txt)
    return out


def _normalize_ab_synthesis(data: Any) -> Any:
    """Salvage minor LLM shape drift into clean flat string lists."""
    if not isinstance(data, dict):
        return data
    return {
        "winner_reasons": _coerce_str_list(data.get("winner_reasons") or data.get("reasons")),
        "loser_strengths": _coerce_str_list(data.get("loser_strengths") or data.get("runner_up_strengths")),
        "segment_notes": _coerce_str_list(data.get("segment_notes") or data.get("segments")),
        "recommendations": _coerce_str_list(data.get("recommendations") or data.get("next_actions")),
    }


async def synthesize_ab(
    *,
    label_a: str,
    label_b: str,
    extraction_a: AdExtraction,
    extraction_b: AdExtraction,
    personas: PersonaSet,
    responses_a: list[PersonaResponse],
    responses_b: list[PersonaResponse],
    pairwise: list[PairwisePersonaOutcome],
    stats: ABStats,
    client=None,
    trace: Optional[EvaluationTrace] = None,
) -> ABSynthesisOutput:
    payload = {
        "label_a": label_a,
        "label_b": label_b,
        "frozen_stats": stats.model_dump(mode="json"),
        "personas": [
            {
                "id": p.id, "segment": p.segment, "stance": p.stance,
                "price_sensitivity": p.price_sensitivity,
                "pain_emphasis": p.pain_emphasis, "interest_emphasis": p.interest_emphasis,
            }
            for p in personas.personas
        ],
        "pairwise": [o.model_dump(mode="json") for o in pairwise],
        "extraction_a": extraction_a.model_dump(mode="json"),
        "extraction_b": extraction_b.model_dump(mode="json"),
        "responses_a": [r.model_dump(mode="json") for r in responses_a],
        "responses_b": [r.model_dump(mode="json") for r in responses_b],
    }
    return await llm.complete_structured(
        model_cls=ABSynthesisOutput,
        system=load_prompt("synthesize_ab"),
        user=untrusted_block("ab_test_data", json.dumps(payload, separators=(",", ":"))),
        prompt_version=PROMPT_VERSIONS["synthesize_ab"],
        stage="synthesize_ab",
        trace=trace,
        client=client,
        temperature=0.3,
        max_tokens=2500,
        normalize=_normalize_ab_synthesis,
    )


async def critic_ab(
    result: ABTestResult, client=None, trace: Optional[EvaluationTrace] = None,
) -> CriticVerdict:
    try:
        compact = {
            "label_a": result.label_a,
            "label_b": result.label_b,
            "stats": result.stats.model_dump(mode="json"),
            "synthesis": result.synthesis.model_dump(mode="json"),
            "obs_a_ids": [o.id for o in (result.extraction_a.observations if result.extraction_a else [])],
            "obs_b_ids": [o.id for o in (result.extraction_b.observations if result.extraction_b else [])],
        }
        return await llm.complete_structured(
            model_cls=CriticVerdict,
            system="You audit synthetic A/B creative test reports for unsupported claims, "
            "invalid evidence ids, contradictions with the frozen stats/verdict, or claims of guaranteed live lift. "
            'JSON only: {"passed": bool, "issues": ["string", ...]} — issues are plain strings. '
            "You CANNOT change scores or stats; only flag issues.",
            user=untrusted_block("ab_report", json.dumps(compact, separators=(",", ":"))),
            prompt_version=PROMPT_VERSIONS["critic"],
            stage="critic_ab",
            trace=trace,
            client=client,
            temperature=0.0,
            max_tokens=1000,
        )
    except LLMError as e:
        return CriticVerdict(passed=False, issues=[f"critic unavailable: {e}"])


# ---------------------------------------------------------------- main A/B execution loop

async def run_ab_pipeline(
    *,
    brief_data: dict,
    image_a: bytes,
    filename_a: str,
    content_type_a: str,
    image_b: bytes,
    filename_b: str,
    content_type_b: str,
    question_ids: list[str],
    label_a: str = "Creative A",
    label_b: str = "Creative B",
    swap_debias: bool = True,
    client=None,
    evaluation_id: Optional[str] = None,
    persona_count: int = PERSONA_COUNT,
    kind: object = "image",
    progress: Optional[Callable[[str, int, int], None]] = None,
) -> ABTestResult:
    """Bounded within-subject A/B pipeline with exact small-sample stats."""
    eid = evaluation_id or f"ab-{uuid.uuid4().hex[:12]}"
    clean_label_a = (label_a or "Creative A").strip()[:80] or "Creative A"
    clean_label_b = (label_b or "Creative B").strip()[:80] or "Creative B"
    model_name = os.getenv("ADTESTPRO_MODEL", "").strip() or DEFAULT_MODEL
    trace = EvaluationTrace(evaluation_id=eid, model=model_name)
    try:
        prompt_kind = normalize_kind(kind)
    except ValueError:
        prompt_kind = "image"
    extract_prompt = EXTRACT_PROMPTS[prompt_kind]
    trace.prompt_hashes = {
        p: prompt_hash(p)
        for p in ("personas", extract_prompt, "respond", "pairwise", "synthesize_ab")
    }
    trace.code_revision = code_revision()
    t0 = time.perf_counter()
    known_media: dict[str, MediaInfo] = {}
    panel = {"done": 0, "total": 0}

    def report(stage: str) -> None:
        if progress is None:
            return
        try:
            progress(stage, panel["done"], panel["total"])
        except Exception:
            logger.debug("A/B progress observer failed", exc_info=True)

    def advance(stage: str) -> None:
        ab_transition(trace, stage)
        report(stage)

    async def _run() -> ABTestResult:
        advance("RECEIVED")
        try:
            brief = parse_brief(brief_data)
            questions = select_questions(question_ids)
            content_a, mime_a, checksum_a, media_a = verify_creative(image_a, filename_a, content_type_a, kind)
            content_b, mime_b, checksum_b, media_b = verify_creative(image_b, filename_b, content_type_b, kind)
        except (BriefInvalid, ImageInvalid, ValidationError, ValueError) as e:
            trace.warnings.append(str(e)[:500])
            status = (
                "extraction_invalid" if isinstance(e, ImageInvalid)
                else "persona_invalid" if isinstance(e, (BriefInvalid, ValidationError, ValueError))
                else "pipeline_error"
            )
            return _finish(status)

        known_media["a"] = media_a
        known_media["b"] = media_b
        if checksum_a == checksum_b:
            trace.warnings.append("Creative A and Creative B are identical files (same SHA-256 checksum).")
        for tag, m in ((clean_label_a, media_a), (clean_label_b, media_b)):
            sw = banner_size_warning(m)
            if sw:
                trace.warnings.append(f"{tag}: {sw}")
        advance("VALIDATED")

        # --- Shared coverage panel (1 panel evaluates BOTH creatives -> within-subject paired design)
        try:
            persona_set = await generate_personas(
                brief, client, trace, n=max(1, min(persona_count, MAX_PERSONAS))
            )
        except PersonaInvalid as e:
            trace.warnings.append(f"persona_invalid: {e}")
            return _finish("persona_invalid", brief=brief, media_a=media_a, media_b=media_b)
        except LLMError as e:
            trace.warnings.append(f"personas provider failure: {e}")
            return _finish(
                "budget_exhausted" if "budget" in str(e).lower() else "pipeline_error",
                brief=brief, media_a=media_a, media_b=media_b,
            )
        panel["total"] = len(persona_set.personas)
        advance("PERSONAS_READY")

        # --- Extract Creative A & Creative B concurrently
        report("EXTRACTING_CREATIVES")
        try:
            extraction_a, extraction_b = await asyncio.gather(
                extract_ad(content_a, mime_a, checksum_a, client, trace, prompt_name=EXTRACT_PROMPTS[media_a.kind]),
                extract_ad(content_b, mime_b, checksum_b, client, trace, prompt_name=EXTRACT_PROMPTS[media_b.kind]),
            )
        except ExtractionInvalid as e:
            trace.warnings.append(f"extraction_invalid: {e}")
            return _finish("extraction_invalid", brief=brief, persona_set=persona_set, media_a=media_a, media_b=media_b)
        advance("EXTRACTIONS_READY")

        # --- Arm 1: Independent Pointwise Rubric Scoring (paired-model invariance: same pool model per persona i)
        ctx = VIEWING_CONTEXT.get(media_a.kind, "")
        panel["done"] = 0
        report("SCORING_A")

        def on_a(done: int, total: int) -> None:
            panel["done"], panel["total"] = done, total
            report("SCORING_A")

        responses_a = await collect_responses(
            persona_set, extraction_a, questions, client, trace, context=ctx, on_answer=on_a
        )

        panel["done"] = 0
        report("SCORING_B")

        def on_b(done: int, total: int) -> None:
            panel["done"], panel["total"] = done, total
            report("SCORING_B")

        responses_b = await collect_responses(
            persona_set, extraction_b, questions, client, trace, context=ctx, on_answer=on_b
        )

        expected = len(persona_set.personas) * len(questions)
        got_a = sum(len(r.answers) for r in responses_a)
        got_b = sum(len(r.answers) for r in responses_b)
        qids = [q.id for q in questions]
        scores_a = aggregate(responses_a, qids)
        scores_b = aggregate(responses_b, qids)
        if got_a < expected * MIN_VALID_FRACTION or got_b < expected * MIN_VALID_FRACTION:
            trace.warnings.append(
                f"incomplete-panel: {clean_label_a}={got_a}/{expected}, {clean_label_b}={got_b}/{expected} (<50%)"
            )
            return _finish(
                "insufficient_evidence",
                brief=brief, persona_set=persona_set, media_a=media_a, media_b=media_b,
                extraction_a=extraction_a, extraction_b=extraction_b,
                responses_a=responses_a, responses_b=responses_b,
                scores_a=scores_a, scores_b=scores_b,
            )
        advance("POINTWISE_READY")

        # --- Arm 2: Blinded Position-Swapped Pairwise Choice
        panel["done"] = 0
        report("COMPARING_PAIRWISE")

        def on_pw(done: int, total: int) -> None:
            panel["done"], panel["total"] = done, total
            report("COMPARING_PAIRWISE")

        pairwise = await collect_pairwise(
            persona_set=persona_set,
            extraction_a=extraction_a,
            extraction_b=extraction_b,
            swap_debias=swap_debias,
            client=client,
            trace=trace,
            context=ctx,
            on_done=on_pw,
        )
        advance("PAIRWISE_READY")

        # --- Exact Small-Sample Statistical Engine (pure Python; FROZEN before synthesis)
        ab_stats = compute_ab_stats(
            evaluation_id=eid,
            panel_size=len(persona_set.personas),
            responses_a=responses_a,
            responses_b=responses_b,
            pairwise=pairwise,
            question_ids=qids,
        )
        frozen_stats = ab_stats.model_dump_json()
        frozen_a = scores_a.model_dump_json()
        frozen_b = scores_b.model_dump_json()
        advance("STATS_COMPUTED")

        # --- Comparative Synthesis + Critic (text only)
        status: str = "complete"
        synth = ABSynthesisOutput()
        report("SYNTHESIZING")
        try:
            synth = await synthesize_ab(
                label_a=clean_label_a,
                label_b=clean_label_b,
                extraction_a=extraction_a,
                extraction_b=extraction_b,
                personas=persona_set,
                responses_a=responses_a,
                responses_b=responses_b,
                pairwise=pairwise,
                stats=ab_stats,
                client=client,
                trace=trace,
            )
        except LLMError as e:
            trace.warnings.append(f"synthesis unavailable: {e}")
            status = "complete_with_warnings"

        uncertainty = [
            f"synthetic paired screening signal (n={ab_stats.panel_size} personas) — validate top direction with live media spend or human testing",
            "small-sample exact tests (Sign, Wilcoxon, Holm-Bonferroni) measure consistency within this synthetic panel, not population conversion lift",
        ]
        if swap_debias:
            uncertainty.append(
                f"position-swap debiasing active: {round(ab_stats.position_consistency_rate * 100)}% of personas stayed order-consistent"
            )
        else:
            uncertainty.append(
                "fast counterbalanced single-pass mode active (half A-first, half B-first); enable dual-pass swap to measure per-persona order consistency"
            )
        if media_a.kind in KIND_UNCERTAINTY:
            uncertainty.insert(0, KIND_UNCERTAINTY[media_a.kind])

        if ab_stats.low_power_warning:
            trace.warnings.append(
                f"Low statistical power (n={ab_stats.panel_size} < {stats_mod.MIN_POWER_N}) — use 12–25 personas for reliable significance testing."
            )
        if swap_debias and ab_stats.position_consistency_rate < stats_mod.MIN_CONSISTENCY_HIGH:
            trace.warnings.append(
                f"Position consistency is {round(ab_stats.position_consistency_rate * 100)}% (<70%) — "
                f"{ab_stats.position_flipped_ties} persona(s) flipped preference when creative order swapped (forced to tie)."
            )

        result = ABTestResult(
            evaluation_id=eid,
            status="complete",  # type: ignore[assignment]
            label_a=clean_label_a,
            label_b=clean_label_b,
            swap_debias=swap_debias,
            media_a=media_a,
            media_b=media_b,
            brief=brief,
            personas=persona_set,
            extraction_a=extraction_a,
            extraction_b=extraction_b,
            responses_a=responses_a,
            responses_b=responses_b,
            scores_a=scores_a,
            scores_b=scores_b,
            pairwise=pairwise,
            stats=ab_stats,
            synthesis=synth,
            uncertainty=uncertainty,
            trace=trace,
        )
        verdict = await critic_ab(result, client, trace)
        if not verdict.passed:
            trace.warnings.extend(verdict.issues[:10])
            status = "complete_with_warnings"

        # Hard invariant: LLM stages NEVER mutate any deterministic number.
        assert ab_stats.model_dump_json() == frozen_stats
        assert scores_a.model_dump_json() == frozen_a
        assert scores_b.model_dump_json() == frozen_b

        if ab_stats.verdict == "inconclusive" and status == "complete":
            status = "complete_high_disagreement"
        elif trace.warnings and status == "complete":
            status = "complete_with_warnings"

        advance("REVIEWED")
        advance("COMPLETE")
        result.status = status  # type: ignore[assignment]
        return _finish_status(result)

    def _finish(
        status: str,
        brief=None, persona_set=None, media_a=None, media_b=None,
        extraction_a=None, extraction_b=None, responses_a=None, responses_b=None,
        scores_a=None, scores_b=None,
    ) -> ABTestResult:
        uncertainty = []
        if media_a is not None and media_a.kind in KIND_UNCERTAINTY:
            uncertainty.append(KIND_UNCERTAINTY[media_a.kind])
        result = ABTestResult(
            evaluation_id=eid,
            status=status,  # type: ignore[assignment]
            label_a=clean_label_a,
            label_b=clean_label_b,
            swap_debias=swap_debias,
            media_a=media_a,
            media_b=media_b,
            brief=brief,
            personas=persona_set,
            extraction_a=extraction_a,
            extraction_b=extraction_b,
            responses_a=responses_a or [],
            responses_b=responses_b or [],
            scores_a=scores_a or ScoreSummary(),
            scores_b=scores_b or ScoreSummary(),
            uncertainty=uncertainty,
            trace=trace,
        )
        return _finish_status(result)

    def _finish_status(result: ABTestResult) -> ABTestResult:
        trace.finished_at = datetime.now(timezone.utc)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        logger.info(
            "ab=%s status=%s verdict=%s winner=%s elapsed_ms=%d calls=%d tokens_in=%d tokens_out=%d cost_usd=%.6f warnings=%d",
            eid, result.status, result.stats.verdict, result.stats.winner, elapsed_ms, len(trace.calls),
            sum(c.input_tokens for c in trace.calls),
            sum(c.output_tokens for c in trace.calls),
            estimate_cost_usd(trace), len(trace.warnings),
        )
        return result

    try:
        return await asyncio.wait_for(_run(), timeout=_pipeline_timeout_s())
    except asyncio.TimeoutError:
        trace.warnings.append("budget_exhausted: wall-clock timeout")
        return _finish("budget_exhausted", media_a=known_media.get("a"), media_b=known_media.get("b"))
    except asyncio.CancelledError:
        trace.warnings.append("cancelled")
        raise
