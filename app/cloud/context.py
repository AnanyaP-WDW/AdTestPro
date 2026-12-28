"""Cloud mode flag, HMAC-verified user context, and credit cost schedule.

When ADTESTPRO_CLOUD_MODE is unset or falsy, AdTestPro runs in its default
open-source single-user mode with zero cloud dependencies loaded.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Optional

CLOUD_USER_HEADER = "x-cloud-user"
FREE_MAX_PERSONAS = 12
PRO_MAX_PERSONAS = 25
MAX_CLOUD_PROBE_TURNS_PER_RUN = 25
_TRUTHY = frozenset({"1", "true", "yes", "on"})


def is_cloud_mode() -> bool:
    return os.getenv("ADTESTPRO_CLOUD_MODE", "").strip().lower() in _TRUTHY


def internal_proxy_secret() -> str:
    raw = os.getenv("INTERNAL_PROXY_SECRET", "").strip()
    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
        raw = raw[1:-1].strip()
    return raw


def trial_credits_amount() -> int:
    try:
        return max(1, int(os.getenv("TRIAL_CREDITS", "6")))
    except ValueError:
        return 6


@dataclass(frozen=True)
class CloudUser:
    uid: str
    email: str
    name: str
    email_verified: bool
    plan: str
    status: str
    credits_monthly: int
    credits_permanent: int

    @property
    def is_pro(self) -> bool:
        return self.plan == "pro" and self.status == "active"

    @property
    def credits_total(self) -> int:
        return max(0, self.credits_monthly) + max(0, self.credits_permanent)

    @property
    def max_personas(self) -> int:
        return PRO_MAX_PERSONAS if self.is_pro else FREE_MAX_PERSONAS


def flash_poll_cost(panel_size: int) -> int:
    return 1 if panel_size <= FREE_MAX_PERSONAS else 2


def ab_test_cost(panel_size: int, swap_debias: bool) -> int:
    if panel_size <= FREE_MAX_PERSONAS:
        return 3 if swap_debias else 2
    return 5 if swap_debias else 4


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(encoded: str) -> bytes:
    pad = "=" * ((4 - len(encoded) % 4) % 4)
    return base64.urlsafe_b64decode(encoded + pad)


def sign_user_header(payload: dict[str, Any], secret: str) -> str:
    """Match cloud-gateway's base64url(json).hmac_sha256_hex format exactly."""
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    encoded = _b64url_encode(raw)
    mac = hmac.new(secret.encode("utf-8"), encoded.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{encoded}.{mac}"


def verify_user_header(
    header_value: Optional[str],
    secret: str,
    *,
    now_sec: Optional[int] = None,
    max_skew_sec: int = 30,
) -> Optional[CloudUser]:
    if not header_value or not secret:
        return None
    encoded, sep, sig = header_value.partition(".")
    if not sep or not encoded or not sig:
        return None

    expected = hmac.new(
        secret.encode("utf-8"), encoded.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None

    try:
        data = json.loads(_b64url_decode(encoded).decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None

    uid = str(data.get("uid") or "").strip()
    ts = data.get("ts")
    if not uid or not isinstance(ts, (int, float)):
        return None
    now = int(time.time()) if now_sec is None else now_sec
    if abs(now - int(ts)) > max_skew_sec:
        return None

    return CloudUser(
        uid=uid,
        email=str(data.get("email") or "").strip(),
        name=str(data.get("name") or "").strip(),
        email_verified=bool(data.get("emailVerified", False)),
        plan=str(data.get("plan") or "free").strip().lower(),
        status=str(data.get("status") or "none").strip().lower(),
        credits_monthly=max(0, int(data.get("creditsMonthly") or 0)),
        credits_permanent=max(0, int(data.get("creditsPermanent") or 0)),
    )


def current_cloud_user(request: Any) -> Optional[CloudUser]:
    return getattr(getattr(request, "state", None), "cloud_user", None)
