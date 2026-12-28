"""Internal HTTP client calling cloud-gateway's private credit control plane (:3001)."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any, Optional

import httpx

from app.cloud.context import internal_proxy_secret

logger = logging.getLogger("adtestpro.cloud.credits")


@dataclass
class CreditReserveError(Exception):
    code: str  # "email_unverified" | "insufficient_credits" | "run_conflict" | "unavailable"
    message: str
    balance: Optional[dict[str, int]] = None

    def __str__(self) -> str:
        return self.message


def gateway_internal_url() -> str:
    return os.getenv("CLOUD_GATEWAY_INTERNAL_URL", "http://cloud-gateway:3001").strip().rstrip("/")


async def reserve_credits(user_id: str, run_id: str, kind: str, cost: int) -> dict[str, Any]:
    """Reserve credits atomically before starting a pipeline run."""
    secret = internal_proxy_secret()
    url = f"{gateway_internal_url()}/internal/credits/reserve"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(
                url,
                headers={"X-Internal-Auth": secret},
                json={"userId": user_id, "runId": run_id, "kind": kind, "cost": cost},
            )
    except Exception as e:
        logger.error("credit reserve failed (network): %s", type(e).__name__)
        raise CreditReserveError("unavailable", "Billing service temporarily unavailable. Please retry.")

    data = {}
    try:
        data = res.json()
    except Exception:
        pass

    if res.status_code == 200 and data.get("ok"):
        return data
    if res.status_code == 403 or data.get("error") == "email_unverified":
        raise CreditReserveError(
            "email_unverified",
            "Verify your email address to unlock your free trial credits and run evaluations.",
            data.get("balance"),
        )
    if res.status_code == 402 or data.get("error") == "insufficient_credits":
        raise CreditReserveError(
            "insufficient_credits",
            f"Not enough credits for this run ({cost} required). Upgrade to Pro to continue.",
            data.get("balance"),
        )
    if res.status_code == 409:
        raise CreditReserveError("run_conflict", "This run id was already processed.")
    logger.error("credit reserve unexpected status=%s", res.status_code)
    raise CreditReserveError("unavailable", "Billing service temporarily unavailable. Please retry.")


async def settle_credits(user_id: str, run_id: str) -> bool:
    """Mark a reserved run as settled once the evaluation report is saved."""
    secret = internal_proxy_secret()
    url = f"{gateway_internal_url()}/internal/credits/settle"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(
                url,
                headers={"X-Internal-Auth": secret},
                json={"userId": user_id, "runId": run_id},
            )
        return res.status_code == 200
    except Exception as e:
        logger.warning("credit settle failed for run=%s: %s", run_id, type(e).__name__)
        return False


async def refund_credits(user_id: str, run_id: str) -> bool:
    """Idempotently refund a reserved run on provider/infrastructure failure (with 1 retry)."""
    secret = internal_proxy_secret()
    url = f"{gateway_internal_url()}/internal/credits/refund"
    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    url,
                    headers={"X-Internal-Auth": secret},
                    json={"userId": user_id, "runId": run_id},
                )
            if res.status_code == 200:
                return bool(res.json().get("refunded", False))
        except Exception as e:
            if attempt == 1:
                logger.error("credit refund failed for run=%s: %s", run_id, type(e).__name__)
    return False
