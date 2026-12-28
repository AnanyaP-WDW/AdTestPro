"""Rigorous offline tests for AdTestPro Cloud mode (ADTESTPRO_CLOUD_MODE=1).

Tests HMAC trust boundary, multi-tenant isolation (IDOR), per-user ACTIVE slot,
non-blocking 303 -> /live redirect, credit reservation/settlement/refund,
server-side probe cap, disabled v1 routes, and Free vs Pro PDF watermarks.
"""

from __future__ import annotations

import io
import time
from typing import Any, Optional

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.cloud import credits_client, pg_runs
from app.cloud.context import (
    CLOUD_USER_HEADER,
    ab_test_cost,
    flash_poll_cost,
    sign_user_header,
    verify_user_header,
)
from app.core.active import ACTIVE
from app.core.llm import LLMError
from app.core.runs import RunRecordError
from app.main import app
from tests.test_pipeline import full_fake

SECRET = "test-internal-proxy-secret-must-be-32-chars!"


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (120, 120), (30, 75, 200)).save(buf, format="PNG")
    return buf.getvalue()


def _user_headers(
    uid: str = "user-a",
    email: str = "a@example.com",
    *,
    email_verified: bool = True,
    plan: str = "free",
    status: str = "none",
    monthly: int = 0,
    permanent: int = 6,
    ts: Optional[int] = None,
    secret: str = SECRET,
) -> dict[str, str]:
    payload = {
        "uid": uid,
        "email": email,
        "name": uid,
        "emailVerified": email_verified,
        "plan": plan,
        "status": status,
        "creditsMonthly": monthly,
        "creditsPermanent": permanent,
        "ts": int(time.time()) if ts is None else ts,
    }
    return {
        CLOUD_USER_HEADER: sign_user_header(payload, secret),
        "X-Forwarded-Host": "app.adtest.pro",
        "Origin": "https://app.adtest.pro",
    }


def _brief_form(persona_count: int = 2) -> dict[str, Any]:
    return {
        "product_description": "Cold-brew coffee concentrate delivered monthly in recyclable glass bottles.",
        "campaign_objective": "Drive starter-pack trial signups from paid social",
        "age_min": "25",
        "age_max": "40",
        "location": "Austin, USA",
        "interests": "coffee, fitness",
        "pain_points": "rushed mornings, expensive cafes",
        "category_familiarity": "regular",
        "question_ids": "attention,clarity",
        "persona_count": str(persona_count),
        "creative_kind": "image",
    }


class InMemoryCloudStore:
    """In-memory multi-tenant Postgres replacement for offline FastAPI tests."""

    def __init__(self) -> None:
        self.runs: dict[str, dict[str, Any]] = {}
        self.prefs: dict[str, dict[str, Any]] = {}
        self.probe_counts: dict[str, int] = {}

    def save_run(self, user_id: str, result, thumb_uri: Optional[str] = None) -> str:
        from app.core.runs import summarize_result

        self.runs[result.evaluation_id] = {
            "evaluation_id": result.evaluation_id,
            "user_id": user_id,
            "created_at": "2026-12-28T12:00:00+00:00",
            "status": result.status,
            "run_type": "flash_poll",
            "panel_size": len(result.personas.personas) if result.personas else 0,
            "question_ids": [q.question_id for q in result.scores.per_question],
            "overall_mean": result.scores.overall_mean,
            "valid_responses": result.scores.valid_responses,
            "missing_responses": result.scores.missing_responses,
            "model": result.trace.model,
            "thumb_uri": thumb_uri,
            "thumb_uri_b": None,
            "summary": summarize_result(result),
            "result": result.model_dump(mode="json"),
        }
        return result.evaluation_id

    def save_ab_run(self, user_id: str, result, thumb_uri_a=None, thumb_uri_b=None) -> str:
        from app.core.runs import summarize_ab_result

        self.runs[result.evaluation_id] = {
            "evaluation_id": result.evaluation_id,
            "user_id": user_id,
            "created_at": "2026-12-28T12:00:00+00:00",
            "status": result.status,
            "run_type": "ab_test",
            "panel_size": len(result.personas.personas) if result.personas else 0,
            "question_ids": [d.question_id for d in result.stats.per_dimension],
            "overall_mean": result.stats.composite_delta,
            "valid_responses": result.scores_a.valid_responses + result.scores_b.valid_responses,
            "missing_responses": result.scores_a.missing_responses + result.scores_b.missing_responses,
            "model": result.trace.model,
            "thumb_uri": thumb_uri_a,
            "thumb_uri_b": thumb_uri_b,
            "summary": summarize_ab_result(result),
            "result": result.model_dump(mode="json"),
        }
        return result.evaluation_id

    def get_run(self, user_id: str, evaluation_id: str) -> dict[str, Any]:
        row = self.runs.get(evaluation_id)
        if row is None or row["user_id"] != user_id:
            raise RunRecordError(f"unknown evaluation id: {evaluation_id}")
        return row

    def list_runs(self, user_id: str, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        rows = [r for r in self.runs.values() if r["user_id"] == user_id]
        return rows[offset : offset + limit]

    def consume_probe_turn(self, user_id: str, evaluation_id: str, max_turns: int = 25) -> bool:
        row = self.runs.get(evaluation_id)
        if row is None or row["user_id"] != user_id:
            return False
        cur = self.probe_counts.get(evaluation_id, 0)
        if cur >= max_turns:
            return False
        self.probe_counts[evaluation_id] = cur + 1
        return True

    def load_prefs(self, user_id: str) -> dict[str, Any]:
        return dict(self.prefs.get(user_id, {}))

    def save_prefs(self, user_id: str, prefs: dict[str, Any]) -> None:
        self.prefs[user_id] = dict(prefs)

    def clear_prefs(self, user_id: str) -> None:
        self.prefs.pop(user_id, None)


@pytest.fixture
def cloud_env(monkeypatch):
    monkeypatch.setenv("ADTESTPRO_CLOUD_MODE", "1")
    monkeypatch.setenv("INTERNAL_PROXY_SECRET", SECRET)
    monkeypatch.setenv("OPENAI_API_KEY", "test-cloud-provider-key")

    store = InMemoryCloudStore()
    monkeypatch.setattr(pg_runs, "save_run", store.save_run)
    monkeypatch.setattr(pg_runs, "save_ab_run", store.save_ab_run)
    monkeypatch.setattr(pg_runs, "get_run", store.get_run)
    monkeypatch.setattr(pg_runs, "list_runs", store.list_runs)
    monkeypatch.setattr(pg_runs, "consume_probe_turn", store.consume_probe_turn)
    monkeypatch.setattr(pg_runs, "load_prefs", store.load_prefs)
    monkeypatch.setattr(pg_runs, "save_prefs", store.save_prefs)
    monkeypatch.setattr(pg_runs, "clear_prefs", store.clear_prefs)

    credit_log: dict[str, list] = {"reserved": [], "settled": [], "refunded": []}

    async def fake_reserve(user_id: str, run_id: str, kind: str, cost: int):
        credit_log["reserved"].append((user_id, run_id, kind, cost))
        return {"ok": True, "balance": {"total": 5, "monthly": 0, "permanent": 5}}

    async def fake_settle(user_id: str, run_id: str) -> bool:
        credit_log["settled"].append((user_id, run_id))
        return True

    async def fake_refund(user_id: str, run_id: str) -> bool:
        credit_log["refunded"].append((user_id, run_id))
        return True

    monkeypatch.setattr(credits_client, "reserve_credits", fake_reserve)
    monkeypatch.setattr(credits_client, "settle_credits", fake_settle)
    monkeypatch.setattr(credits_client, "refund_credits", fake_refund)

    prev_client = getattr(app.state, "llm_client", None)
    app.state.llm_client = full_fake()
    try:
        yield store, credit_log
    finally:
        app.state.llm_client = prev_client
        ACTIVE.reset()


def test_credit_cost_schedule():
    assert flash_poll_cost(12) == 1
    assert flash_poll_cost(13) == 2
    assert ab_test_cost(12, swap_debias=False) == 2
    assert ab_test_cost(12, swap_debias=True) == 3
    assert ab_test_cost(20, swap_debias=False) == 4
    assert ab_test_cost(20, swap_debias=True) == 5


def test_hmac_header_verification_rejects_expired_and_tampered():
    now = 1_766_860_000
    h = sign_user_header(
        {"uid": "u1", "email": "a@b.com", "name": "A", "emailVerified": True,
         "plan": "pro", "status": "active", "creditsMonthly": 80, "creditsPermanent": 6, "ts": now},
        SECRET,
    )
    user = verify_user_header(h, SECRET, now_sec=now + 5)
    assert user is not None and user.uid == "u1" and user.is_pro and user.credits_total == 86
    assert verify_user_header(h, SECRET, now_sec=now + 60) is None
    assert verify_user_header(h, "wrong-secret", now_sec=now) is None
    assert verify_user_header("tampered." + h.split(".")[1], SECRET, now_sec=now) is None


def test_cloud_trust_boundary_and_disabled_v1_routes(cloud_env):
    c = TestClient(app)
    # Health and static remain accessible without user header.
    assert c.get("/health").status_code == 200
    assert c.get("/static/logo.svg").status_code == 200

    # Unsigned or expired requests are refused with 403.
    assert c.get("/").status_code == 403
    expired = _user_headers(ts=int(time.time()) - 120)
    assert c.get("/", headers=expired).status_code == 403

    # Signed user can access / and /ready, but /settings, /docs, /openapi.json, /api/evaluations are disabled.
    hdrs = _user_headers()
    assert c.get("/", headers=hdrs).status_code == 200
    assert c.get("/ready", headers=hdrs).json() == {"ready": True}
    assert c.get("/settings", headers=hdrs).status_code == 404
    assert c.post("/settings", headers=hdrs).status_code == 404
    assert c.get("/docs", headers=hdrs).status_code == 404
    assert c.get("/openapi.json", headers=hdrs).status_code == 404
    assert c.post("/api/evaluations", headers=hdrs).status_code == 403
    assert c.post("/api/ab-tests", headers=hdrs).status_code == 403


def test_async_redirect_multitenant_isolation_and_probe_cap(cloud_env):
    store, credit_log = cloud_env
    hdr_a = _user_headers("user-a", "a@example.com")
    hdr_b = _user_headers("user-b", "b@example.com")

    # Use TestClient as a context manager so background tasks run on one persistent lifespan event loop.
    with TestClient(app) as c:
        # Free user cannot exceed 12 personas (rejected BEFORE credit reservation).
        r_cap = c.post(
            "/evaluate",
            headers=hdr_a,
            data=_brief_form(persona_count=15),
            files={"image": ("ad.png", _png_bytes(), "image/png")},
        )
        assert r_cap.status_code == 422
        assert credit_log["reserved"] == []

        # Valid submission returns immediate 303 redirect to /runs/{eid}/live (no Cloudflare 524!).
        r = c.post(
            "/evaluate",
            headers=hdr_a,
            data=_brief_form(persona_count=2),
            files={"image": ("ad.png", _png_bytes(), "image/png")},
            follow_redirects=False,
        )
        assert r.status_code == 303
        loc = r.headers["location"]
        assert loc.startswith("/runs/eval-") and loc.endswith("/live")
        eid = loc.split("/")[2]

        # Wait briefly for background FakeOpenAIClient task to settle.
        deadline = time.time() + 5.0
        while time.time() < deadline:
            st = c.get(f"/runs/{eid}/status", headers=hdr_a).json()
            if st["state"] == "done":
                break
            time.sleep(0.05)
        assert c.get(f"/runs/{eid}/status", headers=hdr_a).json()["state"] == "done"
        assert len(credit_log["reserved"]) == 1 and credit_log["reserved"][0][3] == 1
        assert len(credit_log["settled"]) == 1 and credit_log["refunded"] == []

        # Owner can view run, list it, and download PDF; another tenant gets 404 everywhere (zero IDOR).
        assert c.get(f"/runs/{eid}", headers=hdr_a).status_code == 200
        assert eid in c.get("/runs", headers=hdr_a).text
        assert c.get(f"/runs/{eid}", headers=hdr_b).status_code == 404
        assert eid not in c.get("/runs", headers=hdr_b).text
        assert c.get(f"/runs/{eid}/report.pdf", headers=hdr_b).status_code == 404
        assert c.get(f"/runs/{eid}/status", headers=hdr_b).json()["state"] == "unknown"

        # User A's remembered brief does NOT leak into User B's form.
        assert "Cold-brew coffee concentrate" in c.get("/", headers=hdr_a).text
        assert "Cold-brew coffee concentrate" not in c.get("/", headers=hdr_b).text

        # Active slot is per-user: claim slot for user-a, verify user-b still loads / normally.
        assert ACTIVE.claim("eval-busy-a", scope_key="user-a")
        assert c.get("/", headers=hdr_a, follow_redirects=False).status_code == 303
        assert c.get("/", headers=hdr_b, follow_redirects=False).status_code == 200
        ACTIVE.finish("eval-busy-a", scope_key="user-a")

        # Probe ownership + server-side turn cap.
        pid = store.runs[eid]["result"]["personas"]["personas"][0]["id"]
        assert c.post(
            f"/api/runs/{eid}/probe",
            headers=hdr_b,
            json={"persona_id": pid, "message": "Why?", "history": []},
        ).status_code == 404

        store.probe_counts[eid] = 25
        assert c.post(
            f"/api/runs/{eid}/probe",
            headers=hdr_a,
            json={"persona_id": pid, "message": "Why?", "history": []},
        ).status_code == 429


def test_provider_failure_triggers_automatic_credit_refund(cloud_env, monkeypatch):
    _, credit_log = cloud_env

    async def boom(*args, **kwargs):
        raise LLMError("upstream 503")

    monkeypatch.setattr("app.routers.pages.run_pipeline", boom)

    with TestClient(app) as c:
        hdr_a = _user_headers("user-a", "a@example.com")
        r = c.post(
            "/evaluate",
            headers=hdr_a,
            data=_brief_form(persona_count=2),
            files={"image": ("ad.png", _png_bytes(), "image/png")},
            follow_redirects=False,
        )
        assert r.status_code == 303
        eid = r.headers["location"].split("/")[2]

        deadline = time.time() + 5.0
        st = {}
        while time.time() < deadline:
            st = c.get(f"/runs/{eid}/status", headers=hdr_a).json()
            if st["state"] == "failed":
                break
            time.sleep(0.05)

        assert st["state"] == "failed"
        assert st["refunded"] is True
        assert len(credit_log["refunded"]) == 1
        assert credit_log["settled"] == []


def test_free_vs_pro_pdf_watermark(cloud_env, monkeypatch):
    _, _ = cloud_env
    captured_html: list[str] = []

    def fake_render_pdf(html: str) -> bytes:
        captured_html.append(html)
        return b"%PDF-1.4 fake"

    monkeypatch.setattr("app.routers.pages.engine_available", lambda: True)
    monkeypatch.setattr("app.routers.pages.render_pdf", fake_render_pdf)

    with TestClient(app) as c:
        hdr_free = _user_headers("user-a", "a@example.com", plan="free", status="none")
        hdr_pro = _user_headers("user-a", "a@example.com", plan="pro", status="active", monthly=100)

        r = c.post(
            "/evaluate",
            headers=hdr_free,
            data=_brief_form(persona_count=2),
            files={"image": ("ad.png", _png_bytes(), "image/png")},
            follow_redirects=False,
        )
        eid = r.headers["location"].split("/")[2]
        deadline = time.time() + 5.0
        while time.time() < deadline:
            if c.get(f"/runs/{eid}/status", headers=hdr_free).json()["state"] == "done":
                break
            time.sleep(0.05)

        r_free_pdf = c.get(f"/runs/{eid}/report.pdf", headers=hdr_free)
        assert r_free_pdf.status_code == 200
        assert "data:image/svg+xml;base64," in captured_html[-1]  # watermark present on Free

        r_pro_pdf = c.get(f"/runs/{eid}/report.pdf", headers=hdr_pro)
        assert r_pro_pdf.status_code == 200
        # Logo SVG is present, diagonal watermark background-image is absent on Pro!
        assert "pdf-watermark" not in captured_html[-1] or "background-image: url('')" in captured_html[-1] or captured_html[-1].count("data:image/svg+xml;base64,") < captured_html[-2].count("data:image/svg+xml;base64,")


def test_cloud_ui_chrome_and_verification_banner(cloud_env):
    c = TestClient(app)
    unverified_html = c.get("/", headers=_user_headers(email_verified=False, permanent=0)).text
    assert 'data-cloud-mode="1"' in unverified_html
    assert "/static/cloud.js" in unverified_html
    assert "cloud-verify-banner" in unverified_html
    assert "Upgrade to Pro" in unverified_html
    assert 'href="/settings"' not in unverified_html
    assert 'href="/docs"' not in unverified_html
    assert "onclick=" not in unverified_html

    pro_html = c.get(
        "/",
        headers=_user_headers(email_verified=True, plan="pro", status="active", monthly=100, permanent=6),
    ).text
    assert "cloud-verify-banner" not in pro_html
    assert "Manage billing" in pro_html
    assert ">106<" in pro_html
    assert 'max="25"' in pro_html

