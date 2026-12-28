"""The one evaluation this process is allowed to run at a time (R2).

Process-local by design: the container runs a single uvicorn worker. A second
visitor is redirected to the live view instead of starting another run, and a
finished/abandoned run leaves nothing behind (TTL guard included).
"""

from __future__ import annotations

import asyncio
import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

# Stage -> honest user-facing label. Keys are the pipeline's trace states.
STAGE_LABELS = {
    "RECEIVED": "Validating the brief",
    "VALIDATED": "Building the panel",
    "PERSONAS_READY": "Reading the creative",
    "EXTRACTION_READY": "Asking the panel",
    "RESPONSES_READY": "Scoring responses",
    "AGGREGATED": "Writing the report",  # synthesis runs after aggregation
    "EXTRACTING_CREATIVES": "Reading Creative A & B",
    "EXTRACTIONS_READY": "Scoring Creative A",
    "SCORING_A": "Scoring Creative A",
    "SCORING_B": "Scoring Creative B",
    "POINTWISE_READY": "Running head-to-head comparison",
    "COMPARING_PAIRWISE": "Comparing A vs B (position-swapped)",
    "PAIRWISE_READY": "Computing exact statistics",
    "STATS_COMPUTED": "Writing the A/B report",
    "SYNTHESIZING": "Writing the A/B report",
    "REVIEWED": "Finishing up",
    "COMPLETE": "Finishing up",
}

# Coarse weights. The answered-persona band is the long one (the respond fan-out).
BASE_PERCENT = {
    "RECEIVED": 3, "VALIDATED": 10, "PERSONAS_READY": 20,
    "EXTRACTION_READY": 35, "RESPONSES_READY": 82,
    "AGGREGATED": 85,
    "EXTRACTING_CREATIVES": 22, "EXTRACTIONS_READY": 26,
    "SCORING_A": 26, "SCORING_B": 48, "POINTWISE_READY": 70,
    "COMPARING_PAIRWISE": 70, "PAIRWISE_READY": 88,
    "STATS_COMPUTED": 90, "SYNTHESIZING": 92,
    "REVIEWED": 96, "COMPLETE": 99,
}
PERSONAS_BAND = (35, 82)
AB_BANDS = {
    "SCORING_A": (26, 48),
    "SCORING_B": (48, 70),
    "COMPARING_PAIRWISE": (70, 88),
}


def new_run_id() -> str:
    return f"eval-{uuid.uuid4().hex[:12]}"


def new_ab_run_id() -> str:
    return f"ab-{uuid.uuid4().hex[:12]}"


def ttl_s() -> float:
    """A run older than its own budget plus slack is treated as gone."""
    try:
        return max(60.0, float(os.getenv("ADTESTPRO_PIPELINE_TIMEOUT_S", "300")) + 120)
    except ValueError:
        return 420.0


@dataclass
class ActiveRun:
    evaluation_id: str
    kind: str = "image"
    panel_size: int = 0
    questions: int = 0
    started_at: float = field(default_factory=time.monotonic)
    stage: str = "RECEIVED"
    personas_done: int = 0
    personas_total: int = 0
    _percent: int = 0

    def elapsed_s(self) -> int:
        return max(0, int(time.monotonic() - self.started_at))

    def percent(self) -> int:
        """Monotonic: a retried stage must never move the bar backwards."""
        if self.stage == "EXTRACTION_READY" and self.personas_total:
            lo, hi = PERSONAS_BAND
            frac = min(self.personas_done / self.personas_total, 1.0)
            target = lo + (hi - lo) * frac
        elif self.stage in AB_BANDS and self.personas_total:
            lo, hi = AB_BANDS[self.stage]
            frac = min(self.personas_done / self.personas_total, 1.0)
            target = lo + (hi - lo) * frac
        else:
            target = BASE_PERCENT.get(self.stage, 3)
        self._percent = max(self._percent, int(target))
        return min(self._percent, 99)

    def status(self) -> dict:
        return {
            "state": "running",
            "evaluation_id": self.evaluation_id,
            "is_ab": self.evaluation_id.startswith("ab-"),
            "kind": self.kind,
            "stage": self.stage,
            "stage_label": STAGE_LABELS.get(self.stage, "Working"),
            "percent": self.percent(),
            "personas_done": self.personas_done,
            "personas_total": self.personas_total,
            "panel_size": self.panel_size,
            "elapsed_s": self.elapsed_s(),
            "redirect_url": f"/runs/{self.evaluation_id}",
        }


DEFAULT_SCOPE = "local"
FAILURE_TTL_S = 600.0
MAX_FAILURES = 200


def max_concurrent_runs() -> int:
    try:
        return max(1, int(os.getenv("ADTESTPRO_MAX_CONCURRENT_RUNS", "8")))
    except ValueError:
        return 8


class ActiveRegistry:
    def __init__(self) -> None:
        self._runs: dict[str, ActiveRun] = {}
        # evaluation_id -> (scope_key, error_message, refunded, recorded_monotonic)
        self._failed: dict[str, tuple[str, str, bool, float]] = {}

    def _prune_stale(self) -> None:
        limit = ttl_s()
        stale = [k for k, r in self._runs.items() if r.elapsed_s() > limit]
        for k in stale:
            self._runs.pop(k, None)
        now = time.monotonic()
        expired_f = [eid for eid, (_, _, _, ts) in self._failed.items() if now - ts > FAILURE_TTL_S]
        for eid in expired_f:
            self._failed.pop(eid, None)

    def claim(self, evaluation_id: str, *, kind: str = "image",
              panel_size: int = 0, questions: int = 0,
              scope_key: str = DEFAULT_SCOPE) -> bool:
        """Synchronous check-and-set: no awaits, so one event loop cannot race."""
        self._prune_stale()
        if scope_key in self._runs:
            return False
        if scope_key != DEFAULT_SCOPE and len(self._runs) >= max_concurrent_runs():
            return False
        self._runs[scope_key] = ActiveRun(
            evaluation_id=evaluation_id, kind=kind,
            panel_size=panel_size, questions=questions,
        )
        return True

    def is_globally_busy(self, scope_key: str = DEFAULT_SCOPE) -> bool:
        self._prune_stale()
        return scope_key != DEFAULT_SCOPE and scope_key not in self._runs and len(self._runs) >= max_concurrent_runs()

    def current(self, scope_key: str = DEFAULT_SCOPE) -> Optional[ActiveRun]:
        run = self._runs.get(scope_key)
        if run is not None and run.elapsed_s() > ttl_s():
            self._runs.pop(scope_key, None)
            return None
        return run

    def update(self, stage: str, personas_done: int = 0, personas_total: int = 0,
               *, scope_key: str = DEFAULT_SCOPE) -> None:
        run = self._runs.get(scope_key)
        if run is None:
            return
        if stage:
            run.stage = stage
        if personas_total:
            run.personas_done = personas_done
            run.personas_total = personas_total

    def progress_callback(self, scope_key: str = DEFAULT_SCOPE):
        def _cb(stage: str, personas_done: int = 0, personas_total: int = 0) -> None:
            self.update(stage, personas_done, personas_total, scope_key=scope_key)
        return _cb

    def finish(self, evaluation_id: Optional[str] = None,
               *, scope_key: str = DEFAULT_SCOPE) -> None:
        run = self._runs.get(scope_key)
        if run is not None and (evaluation_id is None or run.evaluation_id == evaluation_id):
            self._runs.pop(scope_key, None)

    def record_failure(self, evaluation_id: str, message: str, *,
                       refunded: bool = False, scope_key: str = DEFAULT_SCOPE) -> None:
        self._prune_stale()
        self._failed[evaluation_id] = (scope_key, message, refunded, time.monotonic())
        while len(self._failed) > MAX_FAILURES:
            self._failed.pop(next(iter(self._failed)))

    def get_failure(self, evaluation_id: str,
                    *, scope_key: str = DEFAULT_SCOPE) -> Optional[dict]:
        self._prune_stale()
        entry = self._failed.get(evaluation_id)
        if entry is None:
            return None
        owner, message, refunded, _ = entry
        if owner != scope_key:
            return None
        return {"error": message, "refunded": refunded}

    def reset(self) -> None:
        self._runs.clear()
        self._failed.clear()


ACTIVE = ActiveRegistry()


def consume_task_error(task: "asyncio.Task") -> None:
    """Mark a detached task's exception as retrieved (the route already handled it)."""
    if not task.cancelled():
        task.exception()
