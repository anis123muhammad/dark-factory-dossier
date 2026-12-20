"""Input parsing and validation shared by the endpoints (spec §3.5, §4, §5)."""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from starlette.requests import Request

from app.errors import malformed, validation

_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_DIGITS = re.compile(r"^[0-9]+$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+$")
_RFC3339 = re.compile(
    r"^\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})$"
)


def normalise_domain(raw: str) -> str:
    """Normalise a domain (§4) and reject anything that is not then a valid host name."""
    domain = raw.strip().lower()
    if domain.endswith("."):
        domain = domain[:-1]
    if domain.startswith("www."):
        domain = domain[4:]
    if not domain or len(domain) > 253:
        raise validation("domain is not a valid host name")
    labels = domain.split(".")
    if len(labels) < 2 or not all(_LABEL.match(label) for label in labels):
        raise validation("domain is not a valid host name")
    return domain


def parse_int_param(raw: str | None, name: str, default: int, minimum: int, maximum: int | None) -> int:
    """An integer query parameter written as plain decimal digits (§5)."""
    if raw is None:
        return default
    if not _DIGITS.match(raw):
        raise validation(f"{name} must be written as plain decimal digits")
    value = int(raw)
    if value < minimum or (maximum is not None and value > maximum):
        raise validation(f"{name} is out of range")
    return value


def is_email(value: str) -> bool:
    return bool(_EMAIL.match(value))


def parse_rfc3339(value: str) -> datetime:
    """An RFC 3339 timestamp with an explicit offset; anything else is 422."""
    if not _RFC3339.match(value):
        raise validation("timestamp must be RFC 3339 with an explicit offset")
    text = value.replace("t", "T").replace(" ", "T")
    if text[-1] in "Zz":
        text = text[:-1] + "+00:00"
    try:
        moment = datetime.fromisoformat(text)
    except ValueError as exc:
        raise validation("timestamp must be RFC 3339 with an explicit offset") from exc
    if moment.tzinfo is None:
        raise validation("timestamp must carry an explicit offset")
    return moment


async def json_object(request: Request) -> dict[str, Any]:
    """The request body as a JSON object; anything that does not parse as one is 400."""
    raw = await request.body()
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise malformed() from exc
    if not isinstance(body, dict):
        raise malformed("request body must be a JSON object")
    return body


def check_types(body: dict[str, Any], names: tuple[str, ...]) -> None:
    """Wrong JSON types are reported (400) before missing or invalid values (422)."""
    for name in names:
        if name in body and not isinstance(body[name], str):
            raise malformed(f"{name} must be a string")


def check_present(body: dict[str, Any], names: tuple[str, ...]) -> None:
    for name in names:
        if name not in body:
            raise validation(f"{name} is required")
