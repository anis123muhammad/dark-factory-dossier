"""HTTP routes (spec §3, §6, §8, §10)."""

from __future__ import annotations

import logging
from typing import Any

from starlette.applications import Starlette
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from app import config
from app.auth import authenticate
from app.errors import ApiError, JSONResp, error_response
from app.service import BuildEngine, Result, Service
from app.validation import json_object, parse_int_param

log = logging.getLogger("dossier")


def _json(result: Result) -> Response:
    if result.body is None:
        return Response(status_code=result.status)
    return JSONResp(result.body, status_code=result.status)


def _no_content() -> Response:
    return Response(status_code=204)


def create_app(engine: BuildEngine | None = None, *, live_mode: bool | None = None) -> Starlette:
    if engine is None:
        from app.build import ResearchEngine  # imported lazily: tests inject their own engine

        engine = ResearchEngine()
    service = Service(engine, live_mode=config.nimble_live_mode() if live_mode is None else live_mode)

    async def health(request: Request) -> Response:
        return JSONResp({"status": "ok"})

    async def reset(request: Request) -> Response:
        await service.reset(await json_object(request))
        return _no_content()

    async def set_clock(request: Request) -> Response:
        service.set_clock(await json_object(request))
        return _no_content()

    async def export_state(request: Request) -> Response:
        return JSONResp(service.export_state())

    async def import_state(request: Request) -> Response:
        service.import_state(await json_object(request))
        return _no_content()

    async def signup(request: Request) -> Response:
        return _json(await service.signup(await json_object(request)))

    async def login(request: Request) -> Response:
        return _json(await service.login(await json_object(request)))

    async def create_dossier(request: Request) -> Response:
        user_id = authenticate(request, service.state)
        key = request.headers.get("idempotency-key")
        service._idem_key(key)  # 400/422 for a missing or oversized key, before the body is read
        body: dict[str, Any] = await json_object(request)
        user_id = authenticate(request, service.state)  # the body read awaited: re-check (reset/import)
        return _json(service.create_dossier(user_id, request.url.path, key, body))

    async def list_dossiers(request: Request) -> Response:
        authenticate(request, service.state)
        params = request.query_params
        limit = parse_int_param(params.get("limit"), "limit", 50, 1, 200)
        offset = parse_int_param(params.get("offset"), "offset", 0, 0, None)
        return JSONResp(service.list_dossiers(params.get("q"), limit, offset))

    async def get_dossier(request: Request) -> Response:
        authenticate(request, service.state)
        return JSONResp(service.get_dossier(request.path_params["domain"]))

    async def refresh_dossier(request: Request) -> Response:
        user_id = authenticate(request, service.state)
        key = request.headers.get("idempotency-key")
        return _json(service.refresh_dossier(user_id, request.url.path, key, request.path_params["domain"]))

    async def api_error(request: Request, exc: Exception) -> Response:
        assert isinstance(exc, ApiError)
        return error_response(exc)

    async def http_error(request: Request, exc: Exception) -> Response:
        assert isinstance(exc, StarletteHTTPException)
        if exc.status_code == 404:
            return error_response(ApiError(404, "not_found", "no such resource"))
        if exc.status_code == 405:
            return error_response(ApiError(405, "method_not_allowed", "method not allowed"))
        return error_response(ApiError(exc.status_code, "error", str(exc.detail)))

    async def unexpected(request: Request, exc: Exception) -> Response:
        log.exception("unhandled error")
        return error_response(ApiError(400, "bad_request", "request could not be processed"))

    routes = [
        Route("/health", health, methods=["GET"]),
        Route("/_test/reset", reset, methods=["POST"]),
        Route("/_test/clock", set_clock, methods=["POST"]),
        Route("/_test/export", export_state, methods=["GET"]),
        Route("/_test/import", import_state, methods=["POST"]),
        Route("/auth/signup", signup, methods=["POST"]),
        Route("/auth/login", login, methods=["POST"]),
        Route("/dossiers", create_dossier, methods=["POST"]),
        Route("/dossiers", list_dossiers, methods=["GET"]),
        Route("/dossiers/{domain:path}", get_dossier, methods=["GET"]),
        Route("/dossiers/{domain:path}/refresh", refresh_dossier, methods=["POST"]),
    ]
    app = Starlette(
        routes=routes,
        exception_handlers={ApiError: api_error, StarletteHTTPException: http_error, Exception: unexpected},
    )
    app.state.service = service
    return app
