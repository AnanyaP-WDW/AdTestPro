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


def test_docs_site_urls_links_and_changelog_nav():
    mkdocs_yml = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    assert "site_url: https://docs.adtest.pro/" in mkdocs_yml
    assert "github.io" not in mkdocs_yml
    assert "font: false" in mkdocs_yml
    assert "https://adtest.pro/" in mkdocs_yml
    assert "https://adtest.pro/license" in mkdocs_yml
    assert "project/changelog.md" in mkdocs_yml

    index_md = (DOCS / "index.md").read_text(encoding="utf-8")
    assert "https://adtest.pro/" in index_md
    assert "https://adtest.pro/license" in index_md
    assert "https://adtest.pro/#pricing" in index_md

    licensing_md = (DOCS / "project" / "licensing.md").read_text(encoding="utf-8")
    assert "https://adtest.pro/license" in licensing_md
    assert "adtestpro.com/license" not in licensing_md
    assert "support@adtestpro.com" in licensing_md

    changelog_md = (DOCS / "project" / "changelog.md").read_text(encoding="utf-8")
    assert "## Unreleased" in changelog_md
    assert "v2.0.0" in changelog_md


def test_docs_self_hosted_fonts_zero_cdn():
    css_path = DOCS / "stylesheets" / "extra.css"
    css = css_path.read_text(encoding="utf-8")
    font_urls = re.findall(r'url\(["\']?([^"\')]+?\.woff2)["\']?\)', css)
    assert len(font_urls) >= 2, "Expected self-hosted Inter and JetBrains Mono WOFF2 fonts"
    for rel_url in font_urls:
        assert not rel_url.startswith(("http://", "https://")), f"External font URL disallowed: {rel_url}"
        font_file = (css_path.parent / rel_url).resolve()
        assert font_file.exists(), f"Missing self-hosted font file: {rel_url}"
        assert font_file.read_bytes()[:4] == b"wOF2", f"Invalid WOFF2 magic header in {font_file.name}"

    for path in [ROOT / "mkdocs.yml", css_path, *sorted(DOCS.rglob("*.md"))]:
        text = path.read_text(encoding="utf-8")
        assert "fonts.googleapis.com" not in text, f"External Google Fonts CDN found in {path.relative_to(ROOT)}"
        assert "fonts.gstatic.com" not in text, f"External Google Fonts CDN found in {path.relative_to(ROOT)}"


def test_docs_workflow_keeps_strict_build_without_duplicate_pages_deploy():
    workflow = (ROOT / ".github" / "workflows" / "docs.yml").read_text(encoding="utf-8")
    assert "mkdocs build --strict" in workflow
    assert "deploy-pages" not in workflow
    assert "upload-pages-artifact" not in workflow


def test_no_stale_adtestpro_com_web_links_or_github_io_links():
    stale_re = re.compile(r"https?://(?:www\.)?adtestpro\.com|ananyap-wdw\.github\.io", re.IGNORECASE)
    targets = [
        ROOT / "README.md",
        ROOT / "README.de.md",
        ROOT / "README.es-ES.md",
        ROOT / "README.pt-BR.md",
        ROOT / "README.zh-CN.md",
        ROOT / "pyproject.toml",
        ROOT / "COMMERCIAL_LICENSE.md",
        ROOT / "mkdocs.yml",
        ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml",
        *(p for p in sorted(DOCS.rglob("*.md")) if "archive" not in p.relative_to(DOCS).parts),
    ]
    for path in targets:
        text = path.read_text(encoding="utf-8")
        assert not stale_re.search(text), f"Stale URL found in {path.relative_to(ROOT)}"

    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'Homepage = "https://adtest.pro"' in pyproject
    assert 'Documentation = "https://docs.adtest.pro/"' in pyproject

    commercial = (ROOT / "COMMERCIAL_LICENSE.md").read_text(encoding="utf-8")
    assert "https://adtest.pro/license" in commercial
    assert "support@adtestpro.com" in commercial
