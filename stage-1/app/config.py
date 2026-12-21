"""Runtime configuration from the environment (spec §2)."""

from __future__ import annotations

import os
from urllib.parse import urlparse

LIVE_NIMBLE_HOST = "sdk.nimbleway.com"


def port() -> int:
    raw = os.environ.get("PORT", "").strip()
    return int(raw) if raw.isdigit() else 8080


def nimble_live_mode() -> bool:
    """Spec §8: live providers are `NIMBLE_BASE_URL` unset, or its host `sdk.nimbleway.com`."""
    if "NIMBLE_BASE_URL" not in os.environ:
        return True
    base = os.environ["NIMBLE_BASE_URL"].strip()
    if not base:
        return False
    host = urlparse(base if "://" in base else f"//{base}").hostname or ""
    return host.lower() == LIVE_NIMBLE_HOST
