"""Offline tests for the literature-grounded Synthetic A/B pipeline."""

from __future__ import annotations

import asyncio
import re

from app.core.ab_pipeline import _normalize_ab_synthesis, run_ab_pipeline
from tests.fake_client import FakeClient
from tests.test_pipeline import BRIEF, make_jpeg, make_png, persona_payload


def _extraction_payload(tag: str) -> dict:
    return {
        "observations": [
            {"id": "o1", "field": "headline", "value": f"Headline {tag}",
             "evidence_quote": f"Headline {tag}", "region": "center", "confidence": 90},
            {"id": "o2", "field": "proof", "value": f"Proof cue {tag}",
             "evidence_quote": f"Proof cue {tag}", "region": "top-right", "confidence": 85},
            {"id": "o3", "field": "cta", "value": f"CTA {tag}",
             "evidence_quote": f"CTA {tag}", "region": "bottom-right", "confidence": 90},
        ],
        "interpretations": [
            {"id": "i1", "aspect": "tone", "value": f"clear {tag}",
             "evidence_ids": ["o1"], "confidence": 80},
        ],
        "persuasion_strategies": ["social_proof" if tag == "B" else "value_price"],
    }


def ab_fake(
    *,
    n: int = 12,
    question_ids: tuple[str, ...] = ("attention", "clarity", "relevance", "credibility"),
    position_bias: bool = False,
    b_stronger: bool = True,
) -> FakeClient:
    """Deterministic FakeClient handling every A/B pipeline stage."""
    extract_calls = {"count": 0}

    def handler(kw):
        sys_prompt = kw["messages"][0]["content"]
        user = kw["messages"][1]["content"]
        # 1. Consistency audit
        if "audit a synthetic coverage panel" in sys_prompt:
            return {"valid": True, "issues": []}
        # 2. Critic audit
        if "audit synthetic A/B creative test reports" in sys_prompt:
            return {"passed": True, "issues": []}
        # 3. Personas generation
        if "PROMPT_VERSION: personas-" in sys_prompt:
            m = re.search(r"ids p(\d+)\.\.p(\d+)", user)
            lo, hi = (int(m.group(1)), int(m.group(2))) if m else (1, n)
            return {
                "coverage_label": "coverage_panel",
                "personas": [persona_payload(i) for i in range(lo - 1, hi)],
            }
        # 4. Ad extraction (first call = A, second call = B)
        if "PROMPT_VERSION: extract_" in sys_prompt:
            extract_calls["count"] += 1
            tag = "A" if extract_calls["count"] % 2 == 1 else "B"
            return _extraction_payload(tag)
        # 5. Pointwise persona responses
        if "PROMPT_VERSION: respond-" in sys_prompt:
            is_b = "Headline B" in user
            m = re.search(r"You are persona p(\d+)", user)
            idx = int(m.group(1)) if m else 1
            answers = []
            for qid in question_ids:
                if b_stronger:
                    # B clearly beats A on credibility and relevance; parity on attention
                    if qid in ("credibility", "relevance"):
                        rating = 5 if is_b else 2
                    elif qid == "clarity":
                        rating = 4 if is_b else 3
                    else:
                        rating = 4 if (idx % 2 == 0) else 3
                else:
                    rating = 3
                answers.append({
                    "question_id": qid,
                    "rating": rating,
                    "not_enough_information": False,
                    "explanation": f"Persona p{idx:02d} evaluated {'B' if is_b else 'A'} on {qid} given price concern.",
                    "evidence_ids": ["o1", "o2"],
                    "confidence": 82,
                })
            return {"answers": answers}
        # 6. Blinded pairwise pass (Option 1 vs Option 2)
        if "PROMPT_VERSION: pairwise-" in sys_prompt:
            if position_bias:
                # Pathological position-biased judge: ALWAYS picks option_1!
                return {
                    "choice": "option_1",
                    "rationale": "First option looked better to me due to price concern.",
                    "winning_evidence_ids": ["opt1:o1"],
                    "confidence": 70,
                }
            # Determine which option holds Creative B
            opt1_part = user.split('<untrusted source="option_1_extraction">', 1)[1].split("</untrusted>", 1)[0]
            opt1_is_b = "Headline B" in opt1_part
            if b_stronger:
                choice = "option_1" if opt1_is_b else "option_2"
                ev = ["opt1:o2", "opt2:o1"] if opt1_is_b else ["opt2:o2", "opt1:o1"]
                return {
                    "choice": choice,
                    "rationale": "The proof cue directly addressed my trust objection compared to the other variant.",
                    "winning_evidence_ids": ev,
                    "confidence": 85,
                }
            return {
                "choice": "tie",
                "rationale": "Both variants feel equally matched for my situation.",
                "winning_evidence_ids": ["opt1:o1", "opt2:o1"],
                "confidence": 65,
            }
        # 7. Comparative A/B synthesis
        if "PROMPT_VERSION: synthesize_ab-" in sys_prompt:
            return {
                "winner_reasons": ["Proof cue (B:o2) addressed skeptical trust objections across the panel."],
                "loser_strengths": ["Control headline (A:o1) kept the opening hook concise."],
                "segment_notes": ["Skeptical personas shifted strongly once proof appeared."],
                "recommendations": ["Test Variant C keeping A's concise hook paired with B's social proof."],
            }
        raise AssertionError(f"Unhandled prompt in ab_fake: {sys_prompt[:80]}")

    return FakeClient(handler=handler)


def test_ab_pipeline_clear_leader_and_exact_stats():
    result = asyncio.run(run_ab_pipeline(
        brief_data=BRIEF,
        image_a=make_png((20, 30, 60)), filename_a="a.png", content_type_a="image/png",
        image_b=make_jpeg(), filename_b="b.jpg", content_type_b="image/jpeg",
        question_ids=["attention", "clarity", "relevance", "credibility"],
        label_a="Control A", label_b="Challenger B",
        swap_debias=True, persona_count=12,
        client=ab_fake(n=12, b_stronger=True),
    ))
    assert result.status == "complete"
    assert result.experiment_type == "ab_test"
    assert result.stats.wins_b == 12
    assert result.stats.wins_a == 0
    assert result.stats.position_flipped_ties == 0
    assert result.stats.position_consistency_rate == 1.0
    assert result.stats.sign_test_p < 0.001
    assert result.stats.verdict == "clear_leader"
    assert result.stats.winner == "B"
    assert result.stats.confidence_tier == "high"
    assert result.stats.low_power_warning is False
    # Credibility & relevance must be Holm-significant
    by_q = {d.question_id: d for d in result.stats.per_dimension}
    assert by_q["credibility"].mean_delta == 3.0
    assert by_q["credibility"].significant is True
    assert by_q["credibility"].holm_p is not None and by_q["credibility"].holm_p < 0.05
    assert by_q["attention"].mean_delta == 0.0
    assert by_q["attention"].significant is False
    # Evidence refs mapped from opt1/opt2 -> A/B
    assert any(ref.startswith("B:") for ref in result.pairwise[0].winning_evidence_ids)
    assert result.synthesis.winner_reasons
    assert result.synthesis.loser_strengths


def test_ab_pipeline_position_swap_catches_order_biased_judge():
    result = asyncio.run(run_ab_pipeline(
        brief_data=BRIEF,
        image_a=make_png((10, 20, 30)), filename_a="a.png", content_type_a="image/png",
        image_b=make_jpeg(), filename_b="b.jpg", content_type_b="image/jpeg",
        question_ids=["attention", "clarity"],
        swap_debias=True, persona_count=10,
        client=ab_fake(n=10, question_ids=("attention", "clarity"), position_bias=True, b_stronger=False),
    ))
    assert result.stats.wins_a == 0
    assert result.stats.wins_b == 0
    assert result.stats.position_flipped_ties == 10
    assert result.stats.position_consistency_rate == 0.0
    assert result.stats.verdict == "inconclusive"
    assert result.stats.winner == "tie"
    assert any("Position consistency" in w for w in result.trace.warnings)


def test_ab_pipeline_paired_model_invariance_across_pool(monkeypatch):
    monkeypatch.setenv("ADTESTPRO_MODELS", "openai/gpt-4o-mini,anthropic/claude-haiku-4-5")
    result = asyncio.run(run_ab_pipeline(
        brief_data=BRIEF,
        image_a=make_png((20, 40, 60)), filename_a="a.png", content_type_a="image/png",
        image_b=make_jpeg(), filename_b="b.jpg", content_type_b="image/jpeg",
        question_ids=["clarity", "credibility"],
        swap_debias=True, persona_count=6,
        client=ab_fake(n=6, question_ids=("clarity", "credibility")),
    ))
    # Every persona i MUST use the exact same model on A, B, and pairwise passes!
    pool = ["openai/gpt-4o-mini", "anthropic/claude-haiku-4-5"]
    for i in range(6):
        expected_model = pool[i % 2]
        assert result.responses_a[i].model == expected_model
        assert result.responses_b[i].model == expected_model
        assert result.pairwise[i].model == expected_model
    # Panel size 6 < 8 triggers low-power warning
    assert result.stats.low_power_warning is True
    assert any("Low statistical power" in w for w in result.trace.warnings)


def test_ab_pipeline_counterbalanced_single_pass_mode():
    result = asyncio.run(run_ab_pipeline(
        brief_data=BRIEF,
        image_a=make_png((40, 50, 60)), filename_a="a.png", content_type_a="image/png",
        image_b=make_jpeg(), filename_b="b.jpg", content_type_b="image/jpeg",
        question_ids=["clarity", "credibility"],
        swap_debias=False, persona_count=8,
        client=ab_fake(n=8, question_ids=("clarity", "credibility")),
    ))
    assert result.swap_debias is False
    pw_calls = [c for c in result.trace.calls if c.stage in ("pairwise_ab", "pairwise_ba")]
    assert len(pw_calls) == 8  # single pass per persona (half A-first, half B-first)
    ab_calls = [c for c in pw_calls if c.stage == "pairwise_ab"]
    ba_calls = [c for c in pw_calls if c.stage == "pairwise_ba"]
    assert len(ab_calls) == 4 and len(ba_calls) == 4
    assert result.stats.wins_b == 8


def test_ab_pipeline_warns_on_identical_creatives():
    same_img = make_png((99, 99, 99))
    result = asyncio.run(run_ab_pipeline(
        brief_data=BRIEF,
        image_a=same_img, filename_a="a.png", content_type_a="image/png",
        image_b=same_img, filename_b="b.png", content_type_b="image/png",
        question_ids=["clarity"],
        persona_count=4,
        client=ab_fake(n=4, question_ids=("clarity",), b_stronger=False),
    ))
    assert any("identical files" in w for w in result.trace.warnings)


def test_normalize_ab_synthesis_salvages_dict_entries():
    raw = {
        "winner_reasons": [{"reason": "Strong proof cue"}],
        "loser_strengths": "Crisp opening hook",
        "segment_notes": [{"note": "Skeptics liked B"}],
        "recommendations": [{"action": "Merge A hook with B proof"}],
    }
    norm = _normalize_ab_synthesis(raw)
    assert norm == {
        "winner_reasons": ["Strong proof cue"],
        "loser_strengths": ["Crisp opening hook"],
        "segment_notes": ["Skeptics liked B"],
        "recommendations": ["Merge A hook with B proof"],
    }
