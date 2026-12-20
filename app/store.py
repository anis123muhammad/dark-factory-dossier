"""In-memory service state (spec §4) and its export form (spec §10)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

FIELD_NAMES: tuple[str, ...] = (
    "legal_name",
    "hq_city",
    "ceo",
    "founded_year",
    "headcount_range",
    "funding_total",
)

STATE_BUILDING = "building"
STATE_READY = "ready"
STATE_FAILED = "failed"


def unknown_field() -> dict[str, Any]:
    return {"value": None, "status": "unknown", "citations": []}


def empty_fields() -> dict[str, dict[str, Any]]:
    return {name: unknown_field() for name in FIELD_NAMES}


@dataclass
class User:
    id: str
    email: str
    display_name: str
    password_hash: str

    @property
    def email_key(self) -> str:
        return email_key(self.email)


def email_key(email: str) -> str:
    """Emails are unique case-insensitively (checklist B12 default)."""
    return email.lower()


@dataclass
class BuildHandle:
    """A running build. `pre_*` is the dossier as it was before this build (spec §10 mid-build export)."""

    build_id: str
    epoch: int
    started_at: datetime
    pre_state: str | None
    pre_spent: int
    task: asyncio.Task[None] | None = None


@dataclass
class Dossier:
    id: str
    domain: str
    state: str
    fields: dict[str, dict[str, Any]]
    researched_at: datetime | None
    spent_units: int
    build: BuildHandle | None = None


@dataclass
class IdemRecord:
    """A completed idempotent request: its canonical body and the original response."""

    body: str
    status: int
    response: dict[str, Any]


IdemKey = tuple[str, str, str, str]  # (user_id, method, path, key)


@dataclass
class State:
    users: dict[str, User] = field(default_factory=dict)
    email_index: dict[str, str] = field(default_factory=dict)  # email_key -> user id
    tokens: dict[str, str] = field(default_factory=dict)  # token -> user id
    dossiers: dict[str, Dossier] = field(default_factory=dict)  # normalised domain -> dossier
    idem: dict[IdemKey, IdemRecord] = field(default_factory=dict)

    def add_user(self, user: User) -> None:
        self.users[user.id] = user
        self.email_index[user.email_key] = user.id

    def dossier_ids(self) -> set[str]:
        return {d.id for d in self.dossiers.values()}
