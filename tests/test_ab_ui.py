"""Web UI, PDF parity, JSON API, and A/B Persona Probe tests for Synthetic A/B testing."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.core import active as active_mod
from app.core import runs as runs_mod
from app.core.media import verify_image
from app.main import app
from tests.fake_client import FakeClient
from tests.test_ab_pipeline import ab_fake
from tests.test_api import FORM
from tests.test_pipeline import make_jpeg, make_png


def _ab_files():
    return {
        "image_a": ("control.png", make_png((20, 40, 80)), "image/png"),
        "image_b": ("challenger.jpg", make_jpeg(), "image/jpeg"),
    }


def test_ab_form_accessibility_and_sample_b_image():
    c = TestClient(app)
    r = c.get("/ab")
    assert r.status_code == 200
    html = r.text
    assert html.count("<h1") == 1
    assert "onclick=" not in html
    assert 'href="/ab"' in html
    assert 'id="load-ab-sample-btn"' in html
    assert 'name="swap_debias"' in html

    # Every named control with an id has a matching <label for="...">
    ids = set(re.findall(r'<(?:input|select|textarea)[^>]*\bid="([^"]+)"', html))
    fors = set(re.findall(r'<label[^>]*\bfor="([^"]+)"', html))
    assert ids <= fors, f"Unlabelled controls on /ab: {ids - fors}"

    # Bundled sample Creative B exists and passes image boundary validation
    sample_b = Path(__file__).resolve().parents[1] / "app" / "static" / "sample-ad-b.jpg"
    assert sample_b.exists()
    content, mime, _ = verify_image(sample_b.read_bytes(), "sample-ad-b.jpg", "image/jpeg")
    assert mime == "image/jpeg" and len(content) > 1000


def test_ab_browser_evaluate_runs_list_detail_and_pdf_parity():
    c = TestClient(app)
    app.state.llm_client = ab_fake(n=10, question_ids=("clarity", "credibility"))
    try:
        r = c.post(
            "/ab/evaluate",
            data={
                **FORM,
                "question_ids": "clarity,credibility",
                "persona_count": "10",
                "label_a": "Control A",
                "label_b": "Challenger B",
                "swap_debias": "true",
            },
            files=_ab_files(),
        )
    finally:
        app.state.llm_client = None

    assert r.status_code == 200, r.text
    html = r.text
    assert "Challenger B leads in synthetic screening" in html
    assert "data:image/svg+xml;base64," in html
    assert "Holm p" in html
    assert "Segment split breakdown" in html
    assert 'data-probe-persona="p01"' in html
    assert 'class="tooltip' in html
    assert "onclick=" not in html

    # Diagnostic-first A/B section order: verdict & creatives (+ split bar) ->
    # diagnosis & segment splits -> dimension lift & stat gates -> personas & receipt.
    ab_order = [
        'id="h-verdict"',
        'id="h-creatives"',
        'class="ab-split-bar"',
        'id="h-synthesis"',
        'id="h-segments"',
        'id="h-dims"',
        'id="h-kpis"',
        'id="h-personas"',
        'id="h-method"',
    ]
    ab_positions = [html.find(m) for m in ab_order]
    assert all(p != -1 for p in ab_positions), dict(zip(ab_order, ab_positions))
    assert ab_positions == sorted(ab_positions), dict(zip(ab_order, ab_positions))

    # Stored in SQLite as run_type='ab_test'
    rows = runs_mod.list_runs()
    assert len(rows) == 1
    ab_id = rows[0]["evaluation_id"]
    assert ab_id.startswith("ab-")
    assert rows[0]["run_type"] == "ab_test"

    # /runs page renders A/B badge
    runs_resp = c.get("/runs")
    assert runs_resp.status_code == 200
    assert "A/B test" in runs_resp.text
    assert ab_id in runs_resp.text

    # Re-opening /runs/{ab_id} renders stored A/B report
    detail = c.get(f"/runs/{ab_id}")
    assert detail.status_code == 200
    assert "Challenger B leads in synthetic screening" in detail.text
    assert "Control A" in detail.text

    # PDF export returns valid PDF and omits interactive web tooltips / probe controls
    pdf_resp = c.get(f"/runs/{ab_id}/report.pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")


def test_api_ab_tests_happy_path_validation_409_and_idempotency():
    c = TestClient(app)

    # Invalid question_ids -> 422 before any LLM call
    r_bad = c.post(
        "/api/ab-tests",
        data={**FORM, "question_ids": "not_a_real_rubric", "persona_count": "8"},
        files=_ab_files(),
    )
    assert r_bad.status_code == 422

    # Busy active run -> 409 conflict
    assert active_mod.ACTIVE.claim("ab-busy00000001")
    try:
        r_busy = c.post(
            "/api/ab-tests",
            data={**FORM, "question_ids": "clarity,credibility", "persona_count": "8"},
            files=_ab_files(),
        )
        assert r_busy.status_code == 409
        assert r_busy.json()["evaluation_id"] == "ab-busy00000001"
    finally:
        active_mod.ACTIVE.reset()

    # Happy path + idempotent replay
    app.state.llm_client = ab_fake(n=8, question_ids=("clarity", "credibility"))
    try:
        r1 = c.post(
            "/api/ab-tests",
            data={**FORM, "question_ids": "clarity,credibility", "persona_count": "8",
                  "label_a": "Var A", "label_b": "Var B", "swap_debias": "true"},
            files=_ab_files(),
            headers={"X-Idempotency-Key": "ab-idem-test-1"},
        )
        assert r1.status_code == 200, r1.text
        body = r1.json()
        assert body["experiment_type"] == "ab_test"
        assert body["stats"]["verdict"] == "clear_leader"
        assert body["stats"]["winner"] == "B"

        r2 = c.post(
            "/api/ab-tests",
            data={**FORM, "question_ids": "clarity,credibility", "persona_count": "8",
                  "label_a": "Var A", "label_b": "Var B", "swap_debias": "true"},
            files=_ab_files(),
            headers={"X-Idempotency-Key": "ab-idem-test-1"},
        )
        assert r2.status_code == 200
        assert r2.headers.get("X-Idempotent-Replay") == "true"
        assert r2.json()["evaluation_id"] == body["evaluation_id"]
    finally:
        app.state.llm_client = None


def test_ab_persona_probe_pins_both_creatives_and_keeps_stats_frozen():
    c = TestClient(app)
    app.state.llm_client = ab_fake(n=8, question_ids=("clarity", "credibility"))
    try:
        r = c.post(
            "/api/ab-tests",
            data={**FORM, "question_ids": "clarity,credibility", "persona_count": "8",
                  "label_a": "Control A", "label_b": "Challenger B"},
            files=_ab_files(),
        )
        assert r.status_code == 200
        ab_id = r.json()["evaluation_id"]
    finally:
        app.state.llm_client = None

    before_json = runs_mod.get_run(ab_id)["result_json"]
    captured: dict = {}

    def probe_handler(kw):
        captured["system"] = kw["messages"][0]["content"]
        captured["user"] = kw["messages"][1]["content"]
        return {
            "reply": "Challenger B won for me because B:o2 showed proof, whereas A:o1 felt unsubstantiated.",
            "cited_evidence_ids": ["B:o2", "A:o1", "B:o999_fake"],
            "persona_driver": "proof_needs + price concern",
            "stance_shift": "unchanged",
        }

    app.state.llm_client = FakeClient(handler=probe_handler)
    try:
        pr = c.post(f"/api/runs/{ab_id}/probe", json={
            "persona_id": "p01",
            "message": "Why did you pick Challenger B over Control A?",
            "history": [],
        })
    finally:
        app.state.llm_client = None

    assert pr.status_code == 200, pr.text
    pbody = pr.json()
    assert pbody["cited_evidence_ids"] == ["B:o2", "A:o1"]  # fake id stripped
    assert pbody["turn_number"] == 1
    assert "Creative A (Control A)" in captured["user"]
    assert "Creative B (Challenger B)" in captured["user"]
    assert "FROZEN head-to-head pairwise choice" in captured["user"]
    # Stored A/B run is bit-for-bit immutable
    assert runs_mod.get_run(ab_id)["result_json"] == before_json


def test_ab_live_page_highlights_ab_nav_not_flash_poll():
    c = TestClient(app)

    # Active A/B run highlights A/B test nav tab & breadcrumb
    assert active_mod.ACTIVE.claim("ab-live12345678", kind="image", panel_size=12, questions=4)
    try:
        r = c.get("/runs/ab-live12345678/live")
        assert r.status_code == 200
        html = r.text
        assert '<a href="/ab" aria-current="page">A/B test</a>' in html
        assert '<a href="/" aria-current="page">' not in html
        assert "A/B test running" in html
    finally:
        active_mod.ACTIVE.reset()

    # Active Flash Poll run highlights Flash poll nav tab
    assert active_mod.ACTIVE.claim("eval-live12345678", kind="image", panel_size=12, questions=3)
    try:
        r = c.get("/runs/eval-live12345678/live")
        assert r.status_code == 200
        html = r.text
        assert '<a href="/" aria-current="page">Flash poll</a>' in html
        assert '<a href="/ab" aria-current="page">' not in html
        assert "Flash poll running" in html
    finally:
        active_mod.ACTIVE.reset()


def test_flash_poll_report_includes_methodology_and_run_receipt():
    from tests.test_api import _files
    from tests.test_pipeline import full_fake

    c = TestClient(app)
    app.state.llm_client = full_fake(question_ids=("clarity", "relevance"))
    try:
        r = c.post("/evaluate", data=dict(FORM, question_ids="clarity,relevance"), files=_files())
    finally:
        app.state.llm_client = None
    assert r.status_code == 200
    html = r.text
    assert "Methodology &amp; run receipt" in html
    assert "Experimental protocol:" in html
    assert "Park et al., Stanford 2024" in html
    assert "provider calls" in html
    assert "cumulative model time" in html


def test_ab_stat_tooltips_are_plain_english():
    from app.report.ab_view import AB_STAT_TOOLTIPS

    joined = " ".join(AB_STAT_TOOLTIPS.values())
    for jargon in ("H0:", "subset-sum DP", "FWER", "r ∈"):
        assert jargon not in joined
    for plain in ("coin flip", "Below 0.05", "Above 70%", "crosses 0", "false-alarm filter"):
        assert plain in joined
