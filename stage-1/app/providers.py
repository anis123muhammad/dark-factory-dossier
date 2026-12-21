"""Provider access through WebRouter 0.19.0 (spec §2, §9; checklist A8.10-A8.13, C5).

Every provider request goes through `web_router`. This module knows the unit cost of each
call and how to classify a failed call:

* refused (the provider answered with an error status)           -> costs 0
* not sent (WebRouter refused it locally, e.g. a budget or input) -> costs 0
* unanswered (timeout, connection failure, deadline)              -> full cost
* answered with no page (extract)                                 -> full cost
* anything else we cannot prove was refused                       -> full cost (never under-count)

Classification looks at exception *types* (`ProviderError.original`, `DeadlineExceededError`,
`ExtractFailedError`), never at `ProviderError.kind`, which is "upstream" for both a 503 and a
dropped connection in 0.19.0.
"""

from __future__ import annotations

import enum
import os
from dataclasses import dataclass, field
from typing import Any, Protocol

SEARCH_COST = {"lite": 1, "fast": 5, "deep": 15}  # nimble search, by WebRouter search_depth
EXTRACT_COST_PER_URL = 1  # nimble extract
RESEARCH_COST = 25  # nimble research run, charged when started

PROVIDER = "nimble"


class Outcome(enum.Enum):
    OK = "ok"
    REFUSED = "refused"
    NOT_SENT = "not_sent"
    UNANSWERED = "unanswered"
    NO_PAGE = "no_page"
    UNKNOWN = "unknown"

    @property
    def charged(self) -> bool:
        return self not in (Outcome.REFUSED, Outcome.NOT_SENT)


@dataclass
class SearchHit:
    url: str
    content: str  # the fullest text the search returned for the page (full page at depth "deep")


@dataclass
class Page:
    url: str  # the URL the provider served the text for
    text: str
    provider: str = PROVIDER


@dataclass
class ResearchClaim:
    field: str | None
    url: str
    snippet: str


@dataclass
class ResearchStatus:
    state: str  # queued | running | completed | failed | cancelled
    structured: dict[str, Any] | None = None
    citations: list[ResearchClaim] = field(default_factory=list)


class Gateway(Protocol):
    """What a build needs from the providers. Raises WebRouter exceptions on failure."""

    async def search(self, query: str, depth: str) -> list[SearchHit]: ...

    async def extract(self, url: str) -> Page: ...

    async def submit_research(self, query: str, output_schema: dict[str, Any]) -> Any: ...

    async def research_status(self, job: Any) -> ResearchStatus: ...


# --------------------------------------------------------------- classification
def _error_types() -> dict[str, tuple[type[BaseException], ...]]:
    from web_router import (
        BudgetExceededError,
        ConfigurationError,
        DeadlineExceededError,
        ExtractFailedError,
        InvalidParameterError,
        ProviderError,
        UnsupportedParameterError,
    )

    try:  # private module, but it is where 0.19.0 defines its Nimble transport errors
        from web_router.providers._nimble_errors import NimbleConnectionError, NimbleStatusError
    except ImportError:  # pragma: no cover - only if the pinned version changes
        NimbleConnectionError = NimbleStatusError = ()  # type: ignore[misc,assignment]
    return {
        "deadline": (DeadlineExceededError,),
        "extract_failed": (ExtractFailedError,),
        "provider": (ProviderError,),
        "not_sent": (BudgetExceededError, ConfigurationError, InvalidParameterError, UnsupportedParameterError),
        "status": (NimbleStatusError,) if NimbleStatusError else (),
        "connection": (NimbleConnectionError,) if NimbleConnectionError else (),
    }


_TYPES: dict[str, tuple[type[BaseException], ...]] | None = None


def _types() -> dict[str, tuple[type[BaseException], ...]]:
    global _TYPES
    if _TYPES is None:
        _TYPES = _error_types()
    return _TYPES


def classify(exc: BaseException) -> Outcome:
    """How a failed provider call is charged (see module docstring)."""
    t = _types()
    if isinstance(exc, t["deadline"]):
        return Outcome.UNANSWERED
    if isinstance(exc, t["extract_failed"]):
        call_errors = tuple(getattr(exc, "call_errors", ()) or ())
        if not call_errors:
            return Outcome.NO_PAGE  # Nimble answered 200 with a non-success status: answered, no page
        return classify(call_errors[0])
    if isinstance(exc, t["not_sent"]):
        return Outcome.NOT_SENT
    original = getattr(exc, "original", None)
    if original is not None:
        if t["status"] and isinstance(original, t["status"]):
            return Outcome.REFUSED
        if t["connection"] and isinstance(original, t["connection"]):
            return Outcome.UNANSWERED  # includes NimbleTimeoutError
        if isinstance(original, t["deadline"]):
            return Outcome.UNANSWERED
    return Outcome.UNKNOWN  # charged: we cannot prove the provider refused it


# ---------------------------------------------------------------- WebRouter gateway
class WebRouterGateway:
    """The production gateway: one shared AsyncWebRouter, provider "nimble", retries off."""

    def __init__(self, *, live_mode: bool) -> None:
        # Live Nimble: never give up on a call waiting under 30 s (§8). A float timeout also covers
        # the connect phase (an httpx.Timeout object breaks submit_research in 0.19.0; C5).
        self.timeout = float(os.environ.get("DOSSIER_PROVIDER_TIMEOUT", "60" if live_mode else "20"))
        self._router: Any = None

    def _client(self) -> Any:
        if "NIMBLE_BASE_URL" in os.environ and not os.environ["NIMBLE_BASE_URL"].strip():
            raise RuntimeError("NIMBLE_BASE_URL is set but empty or whitespace")
        if self._router is None:
            from web_router import AsyncWebRouter

            self._router = AsyncWebRouter(
                provider=PROVIDER,
                provider_config={PROVIDER: {"max_retries": 0, "timeout": self.timeout}},
                url_policy=None,
            )
        return self._router

    async def search(self, query: str, depth: str) -> list[SearchHit]:
        response = await self._client().search(
            query, provider=PROVIDER, max_results=10, search_depth=depth, data_apis=False
        )
        # WebRouter fills `content` with the snippet when the provider sent no page text; a snippet is
        # not the page's full text, so only the provider's own `content` counts (else extract the page).
        raw_items = (response.raw or {}).get("results") if isinstance(response.raw, dict) else None
        raw_content = {
            item.get("url"): item.get("content")
            for item in (raw_items or [])
            if isinstance(item, dict)
        }
        hits = []
        for r in response.results:
            if not r.url:
                continue
            content = raw_content.get(r.url)
            hits.append(SearchHit(url=r.url, content=content if isinstance(content, str) else ""))
        return hits

    async def extract(self, url: str) -> Page:
        response = await self._client().extract([url], provider=PROVIDER, format="markdown", data_apis=False)
        for document in response.documents:
            return Page(url=document.url or url, text=document.content or "")
        raise LookupError("extract returned no document")  # unreachable in 0.19.0: it raises instead

    async def submit_research(self, query: str, output_schema: dict[str, Any]) -> Any:
        return await self._client().submit_research(query, provider=PROVIDER, output_schema=output_schema)

    async def research_status(self, job: Any) -> ResearchStatus:
        progress = await job.astatus()
        response = getattr(progress, "response", None)
        if response is None:
            return ResearchStatus(state=str(progress.state))
        structured = response.structured if isinstance(response.structured, dict) else None
        claims = [
            ResearchClaim(field=c.field, url=c.url, snippet=c.snippet or "")
            for c in (response.citations or [])
            if c.url
        ]
        return ResearchStatus(state=str(progress.state), structured=structured, citations=claims)
