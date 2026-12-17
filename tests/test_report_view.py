"""Report view model (report/view.py): derived metrics, edge cases, radar."""

import asyncio

from app.core.models import (
    AdExtraction, AdObservation, EvaluationResult, EvaluationTrace,
    Persona, PersonaDemographics, PersonaSet, ScoreSummary, Theme,
)
from app.report.view import build_report_view
from tests.test_pipeline import BRIEF, full_fake, make_png


def _run(qids):
    from app.core.pipeline import run_pipeline

    return asyncio.run(run_pipeline(
        brief_data=BRIEF, image=make_png(), filename="a.png",
        content_type="image/png", question_ids=qids,
        client=full_fake(question_ids=tuple(qids))))


def test_view_shape_from_real_pipeline():
    v = build_report_view(_run(["attention", "clarity", "relevance"]))
    assert len(v["dims"]) == 3
    assert v["has_ratings"] is True
    assert v["panel_size"] == 12
    assert len(v["heatmap"]["rows"]) == 12
    assert len(v["heatmap"]["cols"]) == 3
    assert all(len(r["cells"]) == 3 for r in v["heatmap"]["rows"])
    assert v["radar_uri"] and v["radar_uri"].startswith("data:image/svg+xml;base64,")
    # distributions sum to the rated count
    for d in v["dims"]:
        assert sum(d["distribution"]) == d["count"]
    # composition totals equal the panel size
    assert v["composition"]["stance"]["total"] == 12
    assert v["composition"]["familiarity"]["total"] == 12
    assert v["theme_rows"] and sum(r["count"] for r in v["theme_rows"]) == v["theme_total"]
    assert v["trace_stats"]["calls"] > 0


def test_radar_requires_at_least_three_rated_dimensions():
    v = build_report_view(_run(["clarity"]))
    assert v["radar_uri"] is None  # a single axis is not a polygon
    assert len(v["dims"]) == 1


def test_view_handles_no_personas_and_no_ratings():
    result = EvaluationResult(
        evaluation_id="eval-empty", status="insufficient_evidence",
        scores=ScoreSummary(), trace=EvaluationTrace(evaluation_id="eval-empty", model="m"))
    v = build_report_view(result, ["clarity"])
    assert v["has_ratings"] is False
    assert v["radar_uri"] is None
    assert v["heatmap"]["rows"] == []
    assert v["composition"]["stance"]["total"] == 0
    assert v["show_confidence"] is False
    assert v["show_model_mix"] is False


def test_configured_pool_shown_before_scoring(monkeypatch):
    monkeypatch.setenv("ADTESTPRO_MODELS", "openai/gpt-4o-mini, z-ai/glm-5.3-flash")
    result = EvaluationResult(
        evaluation_id="eval-fail", status="extraction_invalid",
        scores=ScoreSummary(), trace=EvaluationTrace(evaluation_id="eval-fail", model="m"))
    v = build_report_view(result, ["clarity"])
    assert v["configured_pool"] == ["openai/gpt-4o-mini", "z-ai/glm-5.3-flash"]
    assert v["show_configured_pool"] is True  # no respond calls yet


def test_view_computes_confidence_and_strategies():
    observation = AdObservation(id="o1", field="headline_text", value="Buy now",
                                evidence_quote="Buy now", confidence=80)
    result = EvaluationResult(
        evaluation_id="eval-x", status="complete",
        extraction=AdExtraction(observations=[observation],
                                persuasion_strategies=["scarcity_urgency", "value_price"]),
        personas=PersonaSet(personas=[Persona(
            id="p1", segment="seg", demographics=PersonaDemographics(age=30, location="Austin"),
            pain_emphasis="x", interest_emphasis="y")]),
        themes=[Theme(title="t", sentiment="minority", summary="s")],
        scores=ScoreSummary(), trace=EvaluationTrace(evaluation_id="eval-x", model="m"))
    v = build_report_view(result, [])
    assert v["confidence_rows"] == [
        {"id": "o1", "field": "headline text", "value": "Buy now", "confidence": 80}]
    assert {r["key"] for r in v["strategy_rows"]} == {"scarcity_urgency", "value_price"}
    assert next(r for r in v["theme_rows"] if r["key"] == "minority")["count"] == 1


def test_view_computes_buyer_fit_slices_and_friction_leaks():
    from app.core.models import PersonaAnswer, PersonaResponse
    from app.core.pipeline import aggregate

    personas = [
        Persona(
            id="p1", segment="skeptic",
            demographics=PersonaDemographics(age=32, location="Austin"),
            pain_emphasis="cost", interest_emphasis="coffee",
            stance="skeptical", price_sensitivity="high",
            situation="Tracks monthly spend closely",
            objections=["No guarantee mentioned"],
            proof_needs=["Third-party taste reviews"],
        ),
        Persona(
            id="p2", segment="skeptic-2",
            demographics=PersonaDemographics(age=35, location="Austin"),
            pain_emphasis="cost", interest_emphasis="coffee",
            stance="skeptical", price_sensitivity="high",
            objections=["No guarantee mentioned"],
            proof_needs=["Third-party taste reviews"],
        ),
        Persona(
            id="p3", segment="fan-1",
            demographics=PersonaDemographics(age=28, location="Austin"),
            pain_emphasis="speed", interest_emphasis="remote work",
            stance="receptive", price_sensitivity="low",
            objections=[], proof_needs=[],
        ),
        Persona(
            id="p4", segment="fan-2",
            demographics=PersonaDemographics(age=29, location="Austin"),
            pain_emphasis="speed", interest_emphasis="remote work",
            stance="receptive", price_sensitivity="low",
            objections=[], proof_needs=[],
        ),
    ]
    responses = [
        PersonaResponse(persona_id="p1", answers=[
            PersonaAnswer(question_id="clarity", rating=4, explanation="clear", evidence_ids=["o1"]),
            PersonaAnswer(question_id="credibility", rating=2, explanation="unproven", evidence_ids=["o1"]),
        ]),
        PersonaResponse(persona_id="p2", answers=[
            PersonaAnswer(question_id="clarity", rating=4, explanation="clear", evidence_ids=["o1"]),
            PersonaAnswer(question_id="credibility", rating=2, explanation="unproven", evidence_ids=["o1"]),
        ]),
        PersonaResponse(persona_id="p3", answers=[
            PersonaAnswer(question_id="clarity", rating=5, explanation="clear", evidence_ids=["o1"]),
            PersonaAnswer(question_id="credibility", rating=5, explanation="solid", evidence_ids=["o1"]),
        ]),
        PersonaResponse(persona_id="p4", answers=[
            PersonaAnswer(question_id="clarity", rating=5, explanation="clear", evidence_ids=["o1"]),
            PersonaAnswer(question_id="credibility", not_enough_information=True, explanation="no price"),
        ]),
    ]
    result = EvaluationResult(
        evaluation_id="eval-fit", status="complete",
        extraction=AdExtraction(observations=[
            AdObservation(id="o1", field="headline", value="Fast cold brew", evidence_quote="Fast cold brew", confidence=90),
            AdObservation(id="o2", field="price", value="unknown", confidence=40),
        ]),
        personas=PersonaSet(personas=personas),
        responses=responses,
        scores=aggregate(responses, ["clarity", "credibility"]),
        trace=EvaluationTrace(evaluation_id="eval-fit", model="m"),
    )
    v = build_report_view(result, ["clarity", "credibility"])
    assert v["fit"]["stance_gap"] == 2.0  # receptive 5.0 - skeptical 3.0
    assert v["fit"]["best"]["mean"] == 5.0
    assert v["fit"]["worst"]["mean"] == 3.0
    assert v["fit"]["probe_target"] in ("p1", "p2")
    assert any("Proof gap" in t for t in v["fit"]["takeaways"])
    assert v["friction"]["missing"] == [{"id": "o2", "field": "price"}]
    assert v["friction"]["nei_dims"] == [{"label": "Credibility", "nei": 1}]
    assert v["friction"]["objections"][0]["text"] == "No guarantee mentioned"
    assert v["friction"]["objections"][0]["count"] == 2
    assert v["friction"]["proof_needs"][0]["text"] == "Third-party taste reviews"
    assert v["persona_card_map"]["p1"]["situation"] == "Tracks monthly spend closely"


def test_distribution_svg_renders_curves_mean_and_disagreement_color():
    import base64
    from app.report.charts import distribution_svg
    from app.report.view import QUESTION_LABELS, QUESTION_TOOLTIPS

    assert set(QUESTION_TOOLTIPS) == set(QUESTION_LABELS)
    assert distribution_svg("Clarity", [0, 0, 0, 0, 0]) is None
    assert distribution_svg("Clarity", [1, 2]) is None

    normal = distribution_svg("Clarity", [0, 1, 2, 5, 4], mean=4.0, disagreement=False)
    assert normal and normal.startswith("data:image/svg+xml;base64,")
    svg = base64.b64decode(normal.split(",", 1)[1]).decode("utf-8")
    assert "<path" in svg and "avg 4.00" in svg and "#3b72f6" in svg

    polarized = distribution_svg("Credibility", [5, 1, 0, 1, 5], mean=3.0, disagreement=True)
    svg_p = base64.b64decode(polarized.split(",", 1)[1]).decode("utf-8")
    assert "#d97706" in svg_p and "avg 3.00" in svg_p


def test_radar_svg_has_wide_margins_and_wraps_long_labels():
    import base64
    from app.report.charts import radar_svg

    uri = radar_svg(
        ["Attention", "Clarity", "Relevance", "Credibility", "Information sufficiency"],
        [4.0, 4.75, 4.5, 3.08, 3.6],
    )
    assert uri and uri.startswith("data:image/svg+xml;base64,")
    svg = base64.b64decode(uri.split(",", 1)[1]).decode("utf-8")
    assert 'viewBox="0 0 380 270"' in svg
    assert "<tspan" in svg and "Information" in svg and "sufficiency" in svg
    assert "Credibility" in svg and "Clarity" in svg
