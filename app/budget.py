"""Per-build unit budget (spec §1.2, §9): reserve before dispatch, settle after the outcome."""

from __future__ import annotations

BUILD_UNIT_CAP = 80


class BudgetLedger:
    """Reservation ledger. Single event loop, no awaits inside, so every method is atomic."""

    def __init__(self, cap: int = BUILD_UNIT_CAP) -> None:
        self.cap = cap
        self.committed = 0
        self.reserved = 0

    @property
    def available(self) -> int:
        return self.cap - self.committed - self.reserved

    def try_reserve(self, units: int) -> bool:
        """Reserve `units` if the build's spend could not then exceed the cap."""
        if units < 0 or units > self.available:
            return False
        self.reserved += units
        return True

    def settle(self, reserved: int, charged: int) -> None:
        """Release a reservation, committing `charged` units of it (0 for a refused call)."""
        if charged < 0 or charged > reserved:
            raise ValueError("charge must be between 0 and the reservation")
        self.reserved -= reserved
        self.committed += charged
