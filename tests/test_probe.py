"""Bounded diagnostic persona probe: grounding, immutability, guardrails, CSRF."""

from fastapi.testclient import TestClient

from app.core import llm as llm_mod
from app.core import runs as runs_mod
from app.core.models import MAX_PROBE_TURNS
from app.core.settings import ProviderSettings
from app.main import app
from tests.fake_client import FakeClient
from tests.test_api import FORM, _files
from tests.test_pipeline import full_fake


def _seed_run(c: TestClient) -> str:
    app.state.llm_client = full_fake(question_ids=("clarity", "relevance"))
    try:
        r = c.post("/evaluate", data=dict(FORM, question_ids="clarity,relevance"), files=_files())
        assert r.status_code == 200
        return runs_mod.list_runs()[0]["evaluation_id"]
    finally:
        app.state.llm_client = None


def test_probe_happy_path_filters_evidence_and_preserves_frozen_scores():
    c = TestClient(app)
    eid = _seed_run(c)
    before_json = runs_mod.get_run(eid)["result_json"]

    captured: dict = {}

    def handler(kw):
        captured["system"] = kw["messages"][0]["content"]
        captured["user"] = kw["messages"][1]["content"]
        return {
            "reply": "I gave clarity a 4, but the price concern still blocks me without a guarantee.",
            "cited_evidence_ids": ["o1", "o999_invented", "o1"],
            "persona_driver": "price concern blocks switching",
            "stance_shift": "unchanged",
        }

    app.state.llm_client = FakeClient(handler=handler)
    try:
        r = c.post(f"/api/runs/{eid}/probe", json={
            "persona_id": "p01",
            "message": "What single proof element is missing for you?",
            "history": [],
        })
    finally:
        app.state.llm_client = None

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["reply"].startswith("I gave clarity a 4")
    assert body["cited_evidence_ids"] == ["o1"]  # invented id stripped, dupes removed
    assert body["persona_driver"] == "price concern blocks switching"
    assert body["stance_shift"] == "unchanged"
    assert body["turn_number"] == 1
    assert body["turns_remaining"] == MAX_PROBE_TURNS - 1
    assert body["model"]

    # Prompt pins persona specifics, extraction, frozen answers, and fences user input.
    assert "FROZEN" in captured["system"]
    assert "price concern blocks switching" in captured["user"]
    assert '<untrusted source="user_probe">' in captured["user"]

    # Stored evaluation result and scores are bit-for-bit untouched.
    assert runs_mod.get_run(eid)["result_json"] == before_json


def test_probe_guardrails_404_422_503_502_and_csrf(monkeypatch):
    c = TestClient(app)
    eid = _seed_run(c)

    # Unknown run -> 404
    assert c.post("/api/runs/eval-missing/probe",
                  json={"persona_id": "p01", "message": "Why?"}).status_code == 404

    # Unknown persona -> 404
    assert c.post(f"/api/runs/{eid}/probe",
                  json={"persona_id": "p99", "message": "Why?"}).status_code == 404

    # Empty message -> 422
    assert c.post(f"/api/runs/{eid}/probe",
                  json={"persona_id": "p01", "message": "   "}).status_code == 422

    # Turn cap reached -> 422
    full_history = []
    for i in range(MAX_PROBE_TURNS):
        full_history.append({"role": "user", "content": f"q{i}"})
        full_history.append({"role": "persona", "content": f"a{i}"})
    r_cap = c.post(f"/api/runs/{eid}/probe",
                   json={"persona_id": "p01", "message": "one more", "history": full_history})
    assert r_cap.status_code == 422
    assert "limit" in r_cap.json()["detail"].lower()

    # Unconfigured provider -> 503
    monkeypatch.setattr(app.state, "provider_settings", ProviderSettings(), raising=False)
    app.state.llm_client = None
    r_unconf = c.post(f"/api/runs/{eid}/probe",
                      json={"persona_id": "p01", "message": "Why?"})
    assert r_unconf.status_code == 503

    # Provider failure -> safe 502 (no tracebacks)
    def boom(kw):
        raise llm_mod.LLMError("upstream 500 secret-key-leak")

    app.state.llm_client = FakeClient(handler=boom)
    try:
        r_err = c.post(f"/api/runs/{eid}/probe",
                       json={"persona_id": "p01", "message": "Why?"})
    finally:
        app.state.llm_client = None
    assert r_err.status_code == 502
    assert "secret-key-leak" not in r_err.text

    # Cross-origin POST -> 403 CSRF
    r_csrf = c.post(f"/api/runs/{eid}/probe",
                    json={"persona_id": "p01", "message": "Why?"},
                    headers={"Origin": "https://evil.test"})
    assert r_csrf.status_code == 403
