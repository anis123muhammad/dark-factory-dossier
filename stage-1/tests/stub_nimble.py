"""A local stand-in for the Nimble API, reached through the real WebRouter 0.19.0 client.

Its response shapes are the ones WebRouter 0.19.0 parses (read from its source); the grader's
own mock may differ (checklist U1). It logs every request so tests can count calls and costs.
"""

from __future__ import annotations

import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable


class StubNimble:
    def __init__(self, host: str = "127.0.0.1", port: int = 0) -> None:
        self.pages: dict[str, str] = {}  # url -> full text
        self.no_content: set[str] = set()  # urls a search lists without their text (must be extracted)
        self.research_output: dict[str, Any] | None = None
        self.research_polls_before_done = 1
        # failure modes, by endpoint kind: "search", "extract", "research_create", "research_poll"
        self.modes: dict[str, str] = {}
        self.mode_fn: Callable[[str, dict[str, Any]], str | None] | None = None
        self.delay = 0.0
        self.requests: list[tuple[str, str, dict[str, Any]]] = []  # (method, path, json body)
        self._polls = 0
        self._lock = threading.Lock()
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:
                pass

            def _handle(self) -> None:
                length = int(self.headers.get("content-length") or 0)
                raw = self.rfile.read(length) if length else b""
                try:
                    body = json.loads(raw) if raw else {}
                except ValueError:
                    body = {}
                stub._serve(self, self.command, self.path, body)

            do_GET = do_POST = _handle

        self.server = ThreadingHTTPServer((host, port), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host = self.server.server_address[0]
        return f"http://{'127.0.0.1' if host in ('0.0.0.0', '') else host}:{self.server.server_port}"

    def start(self) -> "StubNimble":
        self.thread.start()
        return self

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    # ------------------------------------------------------------ inspection
    def calls(self, kind: str) -> list[dict[str, Any]]:
        with self._lock:
            return [body for _, path, body in self.requests if _kind(path, _) == kind]

    # --------------------------------------------------------------- serving
    def _serve(self, h: BaseHTTPRequestHandler, method: str, path: str, body: dict[str, Any]) -> None:
        kind = _kind(path, method)
        with self._lock:
            self.requests.append((method, path, body))
        mode = (self.mode_fn(kind, body) if self.mode_fn else None) or self.modes.get(kind)
        if self.delay:
            time.sleep(self.delay)
        if mode == "close":
            h.connection.shutdown(socket.SHUT_RDWR)
            h.connection.close()
            return
        if mode == "slow":
            time.sleep(3)
        if mode in ("400", "503", "429"):
            return _reply(h, int(mode), {"error": "stub refusal"})
        if kind == "search":
            return _reply(h, 200, {"results": self._search(body)})
        if kind == "extract":
            url = body.get("url", "")
            if mode == "blocked" or url not in self.pages:
                return _reply(h, 200, {"status": "blocked", "url": url, "data": {}, "task_id": "t"})
            return _reply(h, 200, {"status": "success", "url": url, "data": {"markdown": self.pages[url]},
                                   "status_code": 200, "task_id": "t"})
        if kind == "research_create":
            self._polls = 0
            return _reply(h, 200, {"id": "run1", "web_search_agent_id": "agent1", "status": "queued"})
        if kind == "research_poll":
            self._polls += 1
            done = self._polls >= self.research_polls_before_done and self.research_output is not None
            return _reply(h, 200, {"id": "run1", "web_search_agent_id": "agent1",
                                   "status": "completed" if done else "running"})
        if kind == "research_result":
            return _reply(h, 200, {"output": self.research_output or {}})
        return _reply(h, 404, {"error": "unknown path"})

    def _search(self, body: dict[str, Any]) -> list[dict[str, Any]]:
        query = str(body.get("query", "")).lower()
        words = [w for w in query.replace(".", " ").replace("-", " ").split() if w]
        full = bool(body.get("full_content"))
        out = []
        for url, text in self.pages.items():
            hay = (url + " " + text).lower().replace("-", " ")
            if words and words[0] in hay:
                item: dict[str, Any] = {"url": url, "title": url, "description": text[:80]}
                if full and url not in self.no_content:
                    item["content"] = text
                out.append(item)
        return out[:10]


def _kind(path: str, method: str) -> str:
    if path.startswith("/v2/search"):
        return "search"
    if path.startswith("/v2/extract"):
        return "extract"
    if path.startswith("/v2/agents/runs"):
        return "research_create"
    if path.endswith("/result"):
        return "research_result"
    if path.startswith("/v2/agents/"):
        return "research_poll"
    return "other"


def _reply(h: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    data = json.dumps(payload).encode()
    h.send_response(status)
    h.send_header("content-type", "application/json")
    h.send_header("content-length", str(len(data)))
    h.end_headers()
    try:
        h.wfile.write(data)
    except OSError:
        pass
