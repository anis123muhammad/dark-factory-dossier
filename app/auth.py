"""Password hashing and bearer tokens (spec §6)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import secrets

from starlette.requests import Request

from app.errors import unauthenticated
from app.store import State

# scrypt cost: ~16 MiB and tens of ms per hash, so 50 concurrent logins fit the 5 s limit on 2 vCPU.
_N, _R, _P = 2**14, 8, 1
_DKLEN = 32


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=_DKLEN, maxmem=64 * 1024 * 1024)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt, _N, _R, _P)
    return "scrypt${}${}${}${}${}".format(
        _N, _R, _P, base64.b64encode(salt).decode(), base64.b64encode(digest).decode()
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, digest_b64 = encoded.split("$")
        if scheme != "scrypt":
            return False
        digest = _scrypt(password, base64.b64decode(salt_b64), int(n), int(r), int(p))
        return hmac.compare_digest(digest, base64.b64decode(digest_b64))
    except (ValueError, TypeError):
        return False


async def hash_password_async(password: str) -> str:
    return await asyncio.to_thread(hash_password, password)


async def verify_password_async(password: str, encoded: str) -> bool:
    return await asyncio.to_thread(verify_password, password, encoded)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def bearer_token(request: Request) -> str | None:
    header = request.headers.get("authorization")
    if not header:
        return None
    scheme, _, token = header.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token or " " in token:
        return None
    return token


def authenticate(request: Request, state: State) -> str:
    """The caller's user id, or 401 for a missing, malformed or unknown token."""
    token = bearer_token(request)
    if token is None:
        raise unauthenticated()
    user_id = state.tokens.get(token)
    if user_id is None or user_id not in state.users:
        raise unauthenticated()
    return user_id
