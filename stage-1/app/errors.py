"""Error envelope (spec §5) and JSON responses (spec §3.5)."""

from __future__ import annotations

import json
from typing import Any

from starlette.responses import JSONResponse

JSON_MEDIA_TYPE = "application/json; charset=utf-8"


class JSONResp(JSONResponse):
    """JSON response that always declares `charset=utf-8` (Starlette adds it only for text/*)."""

    media_type = JSON_MEDIA_TYPE

    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class ApiError(Exception):
    """A 4xx/5xx answer with its spec code; rendered as `{"error": {"code", "message"}}`."""

    def __init__(self, status: int, code: str, message: str | None = None) -> None:
        super().__init__(message or code)
        self.status = status
        self.code = code
        self.message = message or code.replace("_", " ")


def malformed(message: str = "request body is not valid JSON of the expected shape") -> ApiError:
    return ApiError(400, "malformed_request", message)


def missing_idempotency_key() -> ApiError:
    return ApiError(400, "missing_idempotency_key", "Idempotency-Key header is required")


def unauthenticated(message: str = "missing or invalid credentials") -> ApiError:
    return ApiError(401, "unauthenticated", message)


def not_found(message: str = "not found") -> ApiError:
    return ApiError(404, "not_found", message)


def idempotency_key_reuse() -> ApiError:
    return ApiError(409, "idempotency_key_reuse", "this key was already used with a different request body")


def email_taken() -> ApiError:
    return ApiError(409, "email_taken", "email is already registered")


def validation(message: str) -> ApiError:
    return ApiError(422, "validation_failed", message)


def error_response(err: ApiError) -> JSONResp:
    return JSONResp({"error": {"code": err.code, "message": err.message}}, status_code=err.status)
