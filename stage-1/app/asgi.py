"""ASGI entry point: `uvicorn app.asgi:app`."""

from __future__ import annotations

import logging

import web_router  # noqa: F401  - imported at startup so the first build does not pay for it

from app.main import create_app

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # one INFO line per provider request is noise

app = create_app()
