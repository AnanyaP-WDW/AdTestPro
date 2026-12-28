"""Remembered evaluation-form inputs (non-secret UI preferences).

Stored as JSON in the data dir (mode 0600) so the brief, panel size, and selected
questions are prefilled next time. The uploaded image is NEVER persisted.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from app.core.media import KINDS
from app.core.models import MAX_QUESTIONS
from app.core.paths import data_dir

PREFERENCES_FILENAME = "preferences.json"

# Form fields remembered verbatim (strings, so they re-render in inputs).
BRIEF_FIELDS = (
    "product_description", "campaign_objective", "age_min", "age_max", "location",
    "interests", "pain_points", "category_familiarity",
    "gender_constraint", "price_sensitivity", "brand_familiarity",
)
DEFAULT_QUESTIONS = ["attention", "clarity", "relevance"]


def default_path() -> Path:
    return data_dir() / PREFERENCES_FILENAME


def load_prefs(path: Optional[Path] = None, *, user_id: Optional[str] = None) -> dict:
    from app.cloud.context import is_cloud_mode

    if is_cloud_mode() and path is None:
        from app.cloud import pg_runs
        try:
            return pg_runs.load_prefs(user_id or "")
        except Exception:
            return {}
    path = path or default_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_prefs(prefs: dict, path: Optional[Path] = None, *, user_id: Optional[str] = None) -> Optional[Path]:
    from app.cloud.context import is_cloud_mode

    if is_cloud_mode() and path is None:
        from app.cloud import pg_runs
        pg_runs.save_prefs(user_id or "", prefs)
        return None
    path = path or default_path()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(prefs, indent=2), encoding="utf-8")
    os.replace(tmp, path)
    try:
        os.chmod(path, 0o600)  # no keys, but the brief is still private
    except OSError:
        pass
    return path


def clear_prefs(path: Optional[Path] = None, *, user_id: Optional[str] = None) -> None:
    from app.cloud.context import is_cloud_mode

    if is_cloud_mode() and path is None:
        from app.cloud import pg_runs
        try:
            pg_runs.clear_prefs(user_id or "")
        except Exception:
            pass
        return
    path = path or default_path()
    try:
        path.unlink()
    except OSError:
        pass


def snapshot(form: dict, persona_count: int, question_ids: list[str]) -> dict:
    """Build the storable subset from a submitted form."""
    data = {k: str(form.get(k, "") or "") for k in BRIEF_FIELDS}
    data["persona_count"] = int(persona_count)
    data["question_ids"] = [q for q in question_ids if q]
    kind = str(form.get("creative_kind", "image"))
    data["creative_kind"] = kind if kind in KINDS else "image"
    return data


def form_values(prefs: dict) -> dict:
    """Only non-empty remembered fields, safe to render into inputs."""
    return {k: prefs[k] for k in BRIEF_FIELDS if isinstance(prefs.get(k), str) and prefs[k]}


def persona_count(prefs: dict, default: int) -> int:
    try:
        n = int(prefs.get("persona_count", default))
        return n if 1 <= n <= 100 else default
    except (TypeError, ValueError):
        return default


def creative_kind(prefs: dict) -> str:
    """Remembered creative type; unknown/missing values fall back to a plain image."""
    kind = str(prefs.get("creative_kind", "image"))
    return kind if kind in KINDS else "image"


def question_ids(prefs: dict) -> list[str]:
    ids = prefs.get("question_ids")
    if not isinstance(ids, list) or not ids:
        return list(DEFAULT_QUESTIONS)
    return [str(q) for q in ids][:MAX_QUESTIONS]
