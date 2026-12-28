"""Optional multi-tenant cloud adapter (active ONLY when ADTESTPRO_CLOUD_MODE=1)."""

from app.cloud.context import (
    CLOUD_USER_HEADER,
    FREE_MAX_PERSONAS,
    MAX_CLOUD_PROBE_TURNS_PER_RUN,
    PRO_MAX_PERSONAS,
    CloudUser,
    ab_test_cost,
    current_cloud_user,
    flash_poll_cost,
    is_cloud_mode,
    sign_user_header,
    verify_user_header,
)

__all__ = [
    "CLOUD_USER_HEADER",
    "FREE_MAX_PERSONAS",
    "MAX_CLOUD_PROBE_TURNS_PER_RUN",
    "PRO_MAX_PERSONAS",
    "CloudUser",
    "ab_test_cost",
    "current_cloud_user",
    "flash_poll_cost",
    "is_cloud_mode",
    "sign_user_header",
    "verify_user_header",
]
