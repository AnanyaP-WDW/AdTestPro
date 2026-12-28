"""Multi-tenant PostgreSQL 16 storage for evaluation runs and user preferences.

Imports psycopg / psycopg_pool LAZILY so open-source single-user deployments
(requirements.txt) never require PostgreSQL client libraries.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from typing import Any, Optional

from app.cloud.context import MAX_CLOUD_PROBE_TURNS_PER_RUN
from app.core.models import ABTestResult, EvaluationResult

logger = logging.getLogger("adtestpro.cloud.pg_runs")

_pool_lock = threading.Lock()
_pool: Any = None


def _get_pool():
    global _pool
    if _pool is not None:
        return _pool
    with _pool_lock:
        if _pool is not None:
            return _pool
        dsn = os.getenv("DATABASE_URL", "").strip()
        if not dsn:
            raise RuntimeError("DATABASE_URL is required in cloud mode")
        from psycopg_pool import ConnectionPool  # lazy import: cloud-only dependency

        _pool = ConnectionPool(conninfo=dsn, min_size=1, max_size=20, timeout=10.0, open=True)
        return _pool


def close_pool() -> None:
    global _pool
    with _pool_lock:
        if _pool is not None:
            _pool.close()
            _pool = None


def _require_user(user_id: Optional[str]) -> str:
    uid = (user_id or "").strip()
    if not uid:
        raise ValueError("user_id is required in cloud mode")
    return uid


def save_run(user_id: str, result: EvaluationResult, thumb_uri: Optional[str] = None) -> str:
    from app.core.runs import summarize_result

    uid = _require_user(user_id)
    scores = result.scores
    qids = [q.question_id for q in scores.per_question]
    started = result.trace.started_at
    created = started if isinstance(started, datetime) else datetime.now(timezone.utc)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO evaluation_runs (
                    evaluation_id, user_id, created_at, status, run_type, panel_size,
                    question_ids, overall_mean, valid_responses, missing_responses,
                    model, thumb_uri, thumb_uri_b, summary, result_json
                )
                VALUES (%s, %s, %s, %s, 'flash_poll', %s, %s::jsonb, %s, %s, %s, %s, %s, NULL, %s, %s::jsonb)
                ON CONFLICT (evaluation_id) DO UPDATE SET
                    status = EXCLUDED.status,
                    panel_size = EXCLUDED.panel_size,
                    question_ids = EXCLUDED.question_ids,
                    overall_mean = EXCLUDED.overall_mean,
                    valid_responses = EXCLUDED.valid_responses,
                    missing_responses = EXCLUDED.missing_responses,
                    model = EXCLUDED.model,
                    thumb_uri = EXCLUDED.thumb_uri,
                    summary = EXCLUDED.summary,
                    result_json = EXCLUDED.result_json
                WHERE evaluation_runs.user_id = EXCLUDED.user_id
                """,
                (
                    result.evaluation_id,
                    uid,
                    created,
                    result.status,
                    len(result.personas.personas) if result.personas else 0,
                    json.dumps(qids),
                    scores.overall_mean,
                    scores.valid_responses,
                    scores.missing_responses,
                    result.trace.model,
                    thumb_uri,
                    summarize_result(result),
                    json.dumps(result.model_dump(mode="json")),
                ),
            )
        conn.commit()
    return result.evaluation_id


def save_ab_run(
    user_id: str,
    result: ABTestResult,
    thumb_uri_a: Optional[str] = None,
    thumb_uri_b: Optional[str] = None,
) -> str:
    from app.core.runs import summarize_ab_result

    uid = _require_user(user_id)
    qids = [d.question_id for d in result.stats.per_dimension] or [
        q.question_id for q in result.scores_a.per_question
    ]
    started = result.trace.started_at
    created = started if isinstance(started, datetime) else datetime.now(timezone.utc)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO evaluation_runs (
                    evaluation_id, user_id, created_at, status, run_type, panel_size,
                    question_ids, overall_mean, valid_responses, missing_responses,
                    model, thumb_uri, thumb_uri_b, summary, result_json
                )
                VALUES (%s, %s, %s, %s, 'ab_test', %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                ON CONFLICT (evaluation_id) DO UPDATE SET
                    status = EXCLUDED.status,
                    panel_size = EXCLUDED.panel_size,
                    question_ids = EXCLUDED.question_ids,
                    overall_mean = EXCLUDED.overall_mean,
                    valid_responses = EXCLUDED.valid_responses,
                    missing_responses = EXCLUDED.missing_responses,
                    model = EXCLUDED.model,
                    thumb_uri = EXCLUDED.thumb_uri,
                    thumb_uri_b = EXCLUDED.thumb_uri_b,
                    summary = EXCLUDED.summary,
                    result_json = EXCLUDED.result_json
                WHERE evaluation_runs.user_id = EXCLUDED.user_id
                """,
                (
                    result.evaluation_id,
                    uid,
                    created,
                    result.status,
                    len(result.personas.personas) if result.personas else 0,
                    json.dumps(qids),
                    result.stats.composite_delta,
                    result.scores_a.valid_responses + result.scores_b.valid_responses,
                    result.scores_a.missing_responses + result.scores_b.missing_responses,
                    result.trace.model,
                    thumb_uri_a,
                    thumb_uri_b,
                    summarize_ab_result(result),
                    json.dumps(result.model_dump(mode="json")),
                ),
            )
        conn.commit()
    return result.evaluation_id


def get_run(user_id: str, evaluation_id: str) -> dict[str, Any]:
    from psycopg.rows import dict_row
    from app.core.runs import RunRecordError

    uid = _require_user(user_id)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT * FROM evaluation_runs WHERE evaluation_id = %s AND user_id = %s",
                (evaluation_id, uid),
            )
            row = cur.fetchone()
    if row is None:
        raise RunRecordError(f"unknown evaluation id: {evaluation_id}")
    out = dict(row)
    if isinstance(out.get("created_at"), datetime):
        out["created_at"] = out["created_at"].isoformat()
    out["run_type"] = out.get("run_type") or "flash_poll"
    rj = out.get("result_json")
    out["result"] = json.loads(rj) if isinstance(rj, str) else rj
    qids = out.get("question_ids")
    out["question_ids"] = json.loads(qids) if isinstance(qids, str) else (qids or [])
    return out


def list_runs(user_id: str, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
    from psycopg.rows import dict_row

    uid = _require_user(user_id)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT evaluation_id, created_at, status, run_type, panel_size, question_ids,
                       overall_mean, valid_responses, missing_responses, model, summary
                FROM evaluation_runs
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
                """,
                (uid, max(1, limit), max(0, offset)),
            )
            rows = cur.fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        d = dict(r)
        if isinstance(d.get("created_at"), datetime):
            d["created_at"] = d["created_at"].isoformat()
        d["run_type"] = d.get("run_type") or "flash_poll"
        qids = d.get("question_ids")
        d["question_ids"] = json.loads(qids) if isinstance(qids, str) else (qids or [])
        out.append(d)
    return out


def consume_probe_turn(
    user_id: str,
    evaluation_id: str,
    max_turns: int = MAX_CLOUD_PROBE_TURNS_PER_RUN,
) -> bool:
    """Atomically increment probe_turns_used iff below max_turns for the run owner."""
    uid = _require_user(user_id)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE evaluation_runs
                SET probe_turns_used = probe_turns_used + 1
                WHERE evaluation_id = %s
                  AND user_id = %s
                  AND probe_turns_used < %s
                RETURNING probe_turns_used
                """,
                (evaluation_id, uid, max_turns),
            )
            row = cur.fetchone()
        conn.commit()
    return row is not None


def load_prefs(user_id: str) -> dict[str, Any]:
    uid = _require_user(user_id)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT prefs_json FROM user_preferences WHERE user_id = %s",
                (uid,),
            )
            row = cur.fetchone()
    if not row:
        return {}
    data = row[0]
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            return {}
    return data if isinstance(data, dict) else {}


def save_prefs(user_id: str, prefs: dict[str, Any]) -> None:
    uid = _require_user(user_id)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_preferences (user_id, prefs_json, updated_at)
                VALUES (%s, %s::jsonb, now())
                ON CONFLICT (user_id) DO UPDATE SET
                    prefs_json = EXCLUDED.prefs_json,
                    updated_at = now()
                """,
                (uid, json.dumps(prefs)),
            )
        conn.commit()


def clear_prefs(user_id: str) -> None:
    uid = _require_user(user_id)
    pool = _get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM user_preferences WHERE user_id = %s", (uid,))
        conn.commit()
