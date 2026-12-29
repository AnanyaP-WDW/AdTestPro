"""PDF export: route, magic bytes, watermark & commercial opt-out, parity, safe failures."""

import base64
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core import runs as runs_mod
from app.report import pdf as pdf_mod
from app.routers import pages as pages_mod
from tests.test_ab_pipeline import ab_fake
from tests.test_ab_ui import _ab_files
from tests.test_api import FORM, _files
from tests.test_pipeline import full_fake


def _run_and_get_id(c, monkeypatch, fake=None, qids="attention,clarity,relevance"):
    app.state.llm_client = fake or full_fake(question_ids=("attention", "clarity", "relevance"))
    try:
        r = c.post("/evaluate", data=dict(FORM, question_ids=qids), files=_files())
        assert r.status_code == 200
        return runs_mod.list_runs()[0]["evaluation_id"]
    finally:
        app.state.llm_client = None


def test_report_pdf_returns_valid_pdf(monkeypatch):
    pytest.importorskip("weasyprint")
    c = TestClient(app)
    eid = _run_and_get_id(c, monkeypatch)
    r = c.get(f"/runs/{eid}/report.pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    assert len(r.content) > 5000  # a real document, not an error stub
    assert f'adtestpro-{eid}.pdf' in r.headers.get("content-disposition", "")


def test_report_pdf_unknown_id_is_404(monkeypatch):
    pytest.importorskip("weasyprint")
    c = TestClient(app)
    r = c.get("/runs/eval-doesnotexist/report.pdf")
    assert r.status_code == 404


def test_report_pdf_degrades_when_engine_missing(monkeypatch):
    monkeypatch.setattr(pages_mod, "engine_available", lambda: False)
    c = TestClient(app)
    r = c.get("/runs/whatever/report.pdf")
    assert r.status_code == 503
    assert "unavailable" in r.text.lower()


def test_web_and_pdf_render_the_same_sections(monkeypatch):
    """Both surfaces include the shared partial, so their content must match."""
    c = TestClient(app)
    eid = _run_and_get_id(c, monkeypatch)
    row = runs_mod.get_run(eid)
    from app.core.models import EvaluationResult
    result = EvaluationResult.model_validate(row["result"])
    ctx = pages_mod._results_ctx(result, row["question_ids"], row["thumb_uri"], pdf_available=True)
    env = app.state.templates.env

    web = env.get_template("_report_sections.html").render(**ctx, for_pdf=False)
    pdf = env.get_template("_report_sections.html").render(**ctx, for_pdf=True)

    expected_order = [
        'id="at-a-glance"',
        'id="audience-fit"',
        'id="recommendations"',
        'id="themes"',
        'id="visual-summary"',
        'id="scores"',
        'id="panel"',
        'id="evidence"',
        'id="context"',
        'id="provenance"',
    ]
    for surface, html in (("web", web), ("pdf", pdf)):
        for heading in ("Run context", "At a glance", "Audience fit &amp; friction",
                        "Visual summary", "Recommended next actions",
                        "Dimension scores", "Audience themes", "Structured extraction",
                        "Coverage panel", "Methodology &amp; run receipt"):
            assert heading in html, (surface, heading)
        positions = [html.find(m) for m in expected_order]
        assert all(p != -1 for p in positions), (surface, dict(zip(expected_order, positions)))
        assert positions == sorted(positions), (surface, dict(zip(expected_order, positions)))
        # Leaks/objections precede buyer-slice bars inside Audience fit & friction
        if "Directional readout" in html and "Mean score by buyer slice" in html:
            pos_readout = html.find("Directional readout")
            pos_slices = html.find("Mean score by buyer slice")
            assert pos_readout < pos_slices, surface
            if "Top objections &amp; proof gaps" in html:
                assert pos_readout < html.find("Top objections &amp; proof gaps") < pos_slices, surface
    # Compact creative anchor renders on both surfaces; jump link is web-only.
    assert 'creative-anchor' in web and 'creative-anchor' in pdf
    assert 'href="#context"' in web and 'href="#context"' not in pdf
    # Decision-relevant persona specifics render on both surfaces.
    assert "Objections:" in web and "Objections:" in pdf
    assert "Proof needs:" in web and "Proof needs:" in pdf
    # identical core numbers on both surfaces
    assert result.evaluation_id in web and result.evaluation_id in pdf
    if result.scores.overall_mean is not None:
        mean = f"{result.scores.overall_mean:.2f}"
        assert mean in web and mean in pdf
    # Interactive controls (PDF download, persona probe, tooltips) are web-only;
    # distribution curve graphs appear on both surfaces.
    assert "dist-graph__img" in web and "dist-graph__img" in pdf
    assert "report.pdf" in web and "report.pdf" not in pdf
    assert "data-probe-persona" in web and "data-probe-persona" not in pdf
    assert "tooltip__text" in web and "tooltip__text" not in pdf


def test_ab_web_and_pdf_render_diagnostic_section_order():
    """A/B web and PDF both put verdict, creatives, diagnosis, and segment splits before stats tables."""
    c = TestClient(app)
    ab_id = _run_ab_and_get_id(c)
    row = runs_mod.get_run(ab_id)
    from app.core.models import ABTestResult

    result = ABTestResult.model_validate(row["result"])
    ctx = pages_mod._ab_results_ctx(
        result,
        row["question_ids"],
        row.get("thumb_uri"),
        row.get("thumb_uri_b"),
        pdf_available=True,
    )
    env = app.state.templates.env
    web = env.get_template("_ab_report_sections.html").render(**ctx, for_pdf=False)
    pdf = env.get_template("_ab_report_sections.html").render(**ctx, for_pdf=True)

    expected_order = [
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
    for surface, html in (("web", web), ("pdf", pdf)):
        positions = [html.find(m) for m in expected_order]
        assert all(p != -1 for p in positions), (surface, dict(zip(expected_order, positions)))
        assert positions == sorted(positions), (surface, dict(zip(expected_order, positions)))
    assert "data-probe-persona" in web and "data-probe-persona" not in pdf
    assert "tooltip__text" in web and "tooltip__text" not in pdf


def _run_ab_and_get_id(c):
    app.state.llm_client = ab_fake(n=8, question_ids=("clarity", "credibility"))
    try:
        r = c.post(
            "/ab/evaluate",
            data={
                **FORM,
                "question_ids": "clarity,credibility",
                "persona_count": "8",
                "label_a": "Control A",
                "label_b": "Challenger B",
                "swap_debias": "true",
            },
            files=_ab_files(),
        )
        assert r.status_code == 200, r.text
        return runs_mod.list_runs()[0]["evaluation_id"]
    finally:
        app.state.llm_client = None


def _extract_page_watermark_svg(html: str) -> str | None:
    m = re.search(r'background-image:\s*url\("data:image/svg\+xml;base64,([^"]+)"\)', html)
    if not m:
        return None
    return base64.b64decode(m.group(1)).decode("utf-8")


def test_watermark_env_flag_parsing(monkeypatch):
    for val in (None, "", "0", "false", "no", "off", "FALSE"):
        if val is None:
            monkeypatch.delenv(pdf_mod.HIDE_WATERMARK_ENV, raising=False)
        else:
            monkeypatch.setenv(pdf_mod.HIDE_WATERMARK_ENV, val)
        assert pdf_mod.watermark_enabled() is True, f"Expected enabled for {val!r}"

    for val in ("1", "true", "TRUE", "yes", "on", " 1 "):
        monkeypatch.setenv(pdf_mod.HIDE_WATERMARK_ENV, val)
        assert pdf_mod.watermark_enabled() is False, f"Expected disabled for {val!r}"

    svg = pdf_mod.watermark_svg()
    assert pdf_mod.WATERMARK_TEXT in svg
    assert "rotate(-32" in svg
    assert 'fill-opacity="0.06"' in svg
    assert "&lt;script&gt;" in pdf_mod.watermark_svg("<script>")


def test_flash_poll_and_ab_pdf_watermark_default_and_commercial_opt_out(monkeypatch):
    """Watermark renders by default on Flash Poll & A/B PDFs and disappears when opted out."""
    pytest.importorskip("weasyprint")
    c = TestClient(app)
    fp_id = _run_and_get_id(c, monkeypatch)
    ab_id = _run_ab_and_get_id(c)

    captured_html: list[str] = []
    real_render_pdf = pdf_mod.render_pdf

    def spy_render_pdf(html: str, base_url=None) -> bytes:
        captured_html.append(html)
        return real_render_pdf(html, base_url=base_url)

    monkeypatch.setattr(pages_mod, "render_pdf", spy_render_pdf)

    for eid in (fp_id, ab_id):
        # Default: watermark enabled
        monkeypatch.delenv(pdf_mod.HIDE_WATERMARK_ENV, raising=False)
        captured_html.clear()
        r_wm = c.get(f"/runs/{eid}/report.pdf")
        assert r_wm.status_code == 200
        assert r_wm.headers["content-type"] == "application/pdf"
        assert r_wm.content.startswith(b"%PDF")
        assert len(captured_html) == 1
        wm_svg = _extract_page_watermark_svg(captured_html[0])
        assert wm_svg is not None, f"Watermark missing from default PDF HTML for {eid}"
        assert pdf_mod.WATERMARK_TEXT in wm_svg
        assert "rotate(-32" in wm_svg
        assert "background: transparent" in captured_html[0]

        # Commercial opt-out: ADTESTPRO_HIDE_WATERMARK=1 removes watermark cleanly
        monkeypatch.setenv(pdf_mod.HIDE_WATERMARK_ENV, "1")
        captured_html.clear()
        r_clean = c.get(f"/runs/{eid}/report.pdf")
        assert r_clean.status_code == 200
        assert r_clean.headers["content-type"] == "application/pdf"
        assert r_clean.content.startswith(b"%PDF")
        assert len(captured_html) == 1
        assert _extract_page_watermark_svg(captured_html[0]) is None
        assert "background-image:" not in captured_html[0]
        assert "background: #fff" in captured_html[0]
        # Watermarked PDF embeds the extra watermark vector layer vs clean PDF.
        assert len(r_wm.content) > len(r_clean.content)


def test_flash_poll_pdf_context_grid_survives_page_boundary_split(monkeypatch):
    """Direct <img> inside a CSS grid crashes WeasyPrint when the grid splits across pages.

    Wrapping the thumbnail in a block container keeps Run context safe across all font metrics.
    """
    pytest.importorskip("weasyprint")
    c = TestClient(app)
    eid = _run_and_get_id(c, monkeypatch)
    row = runs_mod.get_run(eid)
    from app.core.models import EvaluationResult

    result = EvaluationResult.model_validate(row["result"])
    # Make Run context taller than a single page so WeasyPrint must paginate .ctx-grid.
    result.brief.product_description = ("Detailed product context line. " * 120).strip()
    ctx = pages_mod._results_ctx(result, row["question_ids"], row["thumb_uri"], pdf_available=True)
    ctx.update(
        for_pdf=True,
        app_css=pages_mod._app_css(),
        logo_uri=pages_mod._asset_data_uri("logo.svg"),
        watermark_uri="",
    )
    html = app.state.templates.env.get_template("report_pdf.html").render(**ctx)
    pdf_bytes = pdf_mod.render_pdf(html)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
