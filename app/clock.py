"""Service clock (spec §3.4): moved only by reset and POST /_test/clock."""

from __future__ import annotations

from datetime import datetime, timezone


class Clock:
    """Before the first reset or clock call it follows system time; afterwards it stands still."""

    def __init__(self) -> None:
        self._fixed: datetime | None = None

    def now(self) -> datetime:
        if self._fixed is not None:
            return self._fixed
        return datetime.now(timezone.utc).replace(microsecond=0)

    def set(self, moment: datetime) -> None:
        self._fixed = moment


def format_ts(moment: datetime | None) -> str | None:
    """RFC 3339 with an explicit offset, keeping the offset the clock was set with."""
    if moment is None:
        return None
    return moment.isoformat()
