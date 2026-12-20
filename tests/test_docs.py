"""Offline drift-guard tests for the MkDocs documentation site (docs/)."""

from __future__ import annotations

import re
from pathlib import Path

from app.core.pipeline import QUESTIONS
from app.report.ab_view import AB_STAT_TOOLTIPS
from app.report.view import QUESTION_TOOLTIPS, STATUS_LABELS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def test_tooltips_glossary_covers_all_rubrics_stat_tooltips_and_statuses():
    glossary = (DOCS / "reference" / "tooltips-glossary.md").read_text(encoding="utf-8")

    # Every rubric ID and verbatim tooltip text in QUESTION_TOOLTIPS
    for qid, tip_text in QUESTION_TOOLTIPS.items():
        assert qid in glossary, f"Missing rubric id {qid!r} in tooltips-glossary.md"
        assert tip_text in glossary, f"Drifted tooltip text for {qid!r} in tooltips-glossary.md"

    # Every rubric question text & 1..5 anchors exist
    for qid, q in QUESTIONS.items():
        assert q.text in glossary, f"Missing rubric question for {qid!r}"
        for anchor in q.rubric.values():
            assert anchor in glossary, f"Missing anchor {anchor!r} for {qid!r}"

    # Every A/B statistical tooltip verbatim
    for key, tip_text in AB_STAT_TOOLTIPS.items():
        assert key in glossary, f"Missing A/B stat tooltip key {key!r}"
        assert tip_text in glossary, f"Drifted A/B stat tooltip text for {key!r}"

    # Every terminal status badge
    for status_id in STATUS_LABELS:
        assert status_id in glossary, f"Missing status {status_id!r} in tooltips-glossary.md"


def test_all_docs_images_exist_on_disk():
    img_pattern = re.compile(r'(?:src="([^"]+)"|!\[[^\]]*\]\(([^)]+)\))')
    for md in sorted(DOCS.rglob("*.md")):
        if "archive" in md.relative_to(DOCS).parts:
            continue
        text = md.read_text(encoding="utf-8")
        for m in img_pattern.finditer(text):
            target = (m.group(1) or m.group(2) or "").strip()
            if not target or target.startswith(("http://", "https://", "data:")):
                continue
            resolved = (md.parent / target).resolve()
            assert resolved.exists(), f"Missing image {target!r} referenced in {md.relative_to(ROOT)}"


def test_api_reference_covers_all_core_endpoints():
    api_doc = (DOCS / "reference" / "api.md").read_text(encoding="utf-8")
    for route in (
        "/api/evaluations",
        "/api/ab-tests",
        "/api/runs/{evaluation_id}/probe",
        "/health",
        "/ready",
        "/runs/{evaluation_id}/report.pdf",
        "/runs/{evaluation_id}/status",
    ):
        assert route in api_doc, f"Route {route!r} missing from docs/reference/api.md"


def test_docs_contain_no_secret_tokens():
    secret_re = re.compile(r"sk-(?:proj-|or-v1-|ant-)[A-Za-z0-9_-]{16,}")
    for md in sorted(DOCS.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        assert not secret_re.search(text), f"Potential secret token found in {md.relative_to(ROOT)}"
