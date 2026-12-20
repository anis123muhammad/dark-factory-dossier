"""Build orchestration (spec §8, §9, §4 evidence).

Plan for one build (at most 80 units, reserved before each call):

1. In parallel: start a Nimble research run (25), the one search whose query is exactly the
   normalised domain (deep, 15: full page text), and searches for queries naming the company
   (lite, 1 each) to discover more pages.
2. Extract the discovered pages one URL per call (1 each), keeping a reserve for pages the
   research run cites.
3. Wait for the research run (bounded by the timing rules), then extract its cited pages.
4. Decide each field from the gathered prose with the Appendix A rules; a research claim is
   used only through a citation that itself passes Appendix A.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, TypeVar

from app.providers import (
    EXTRACT_COST_PER_URL,
    PROVIDER,
    RESEARCH_COST,
    SEARCH_COST,
    Gateway,
    Outcome,
    Page,
    ResearchStatus,
    WebRouterGateway,
    classify,
)
from app.service import BuildContext, BuildOutcome
from app.store import FIELD_NAMES, unknown_field
from app.support import company_name, is_header_line, page_sentences, short_excerpt, supports

log = logging.getLogger("dossier.build")
T = TypeVar("T")

MAX_CITATIONS = 3
EXCERPT_LIMIT = 500
RESEARCH_RESERVE = 6  # units kept back for pages the research run cites

RESEARCH_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "legal_name": {"type": "string"},
        "hq_city": {"type": "string"},
        "ceo": {"type": "string"},
        "founded_year": {"type": "integer"},
        "headcount_range": {
            "type": "string",
            "enum": ["1-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000", "10001+"],
        },
        "funding_total": {"type": "integer"},
    },
}


@dataclass
class Timing:
    """Live Nimble: wait for slow calls (§8). Otherwise finish within 10 s when calls answer within 1 s."""

    research_wait: float
    poll_interval: float
    concurrency: int = 10

    @classmethod
    def for_mode(cls, live: bool) -> "Timing":
        # live: searches and extracts wait up to 60 s each (never under 30 s); the research run is awaited
        # until 200 s, leaving room for its cited pages so the build still ends within 300 s.
        return cls(research_wait=200.0, poll_interval=2.0) if live else cls(research_wait=7.0, poll_interval=0.25)


@dataclass
class Gathered:
    pages: "OrderedDict[str, Page]" = field(default_factory=OrderedDict)  # by served URL
    research_claims: list[tuple[str, str]] = field(default_factory=list)  # (url, snippet)
    research_urls: list[str] = field(default_factory=list)
    any_success: bool = False


class ResearchEngine:
    def __init__(self, gateway: Gateway | None = None, timing: Timing | None = None) -> None:
        self._gateway = gateway
        self._timing = timing

    def _gw(self, ctx: BuildContext) -> Gateway:
        if self._gateway is None:
            self._gateway = WebRouterGateway(live_mode=ctx.live_mode)
        return self._gateway

    async def run(self, ctx: BuildContext) -> BuildOutcome:
        run = _BuildRun(ctx, self._gw(ctx), self._timing or Timing.for_mode(ctx.live_mode))
        gathered = await run.gather()
        if not gathered.any_success:
            return BuildOutcome(ok=False, fields=None)
        return BuildOutcome(ok=True, fields=decide_fields(ctx.domain, gathered))


class _BuildRun:
    def __init__(self, ctx: BuildContext, gateway: Gateway, timing: Timing) -> None:
        self.ctx = ctx
        self.gw = gateway
        self.timing = timing
        self.started = time.monotonic()
        self.sem = asyncio.Semaphore(timing.concurrency)
        self.out = Gathered()
        self.domain_search_done = False

    # ---------------------------------------------------------------- calls
    async def _call(self, units: int, fn: Callable[[], Awaitable[T]]) -> tuple[Outcome, T | None]:
        """Reserve, call, settle. A call that cannot be afforded is not made."""
        if not self.ctx.is_current():
            return Outcome.NOT_SENT, None
        if not self.ctx.ledger.try_reserve(units):
            return Outcome.NOT_SENT, None
        async with self.sem:
            try:
                result = await fn()
            except asyncio.CancelledError:
                self._settle(units, units)
                raise
            except Exception as exc:  # noqa: BLE001 - every provider failure is classified
                outcome = classify(exc)
                self._settle(units, units if outcome.charged else 0)
                log.info("provider call failed: %s (%s)", outcome.value, type(exc).__name__)
                return outcome, None
        self._settle(units, units)
        self.out.any_success = True
        return Outcome.OK, result

    def _settle(self, reserved: int, charged: int) -> None:
        self.ctx.ledger.settle(reserved, charged)
        self.ctx.charge(charged)

    # ------------------------------------------------------------- gathering
    async def gather(self) -> Gathered:
        domain = self.ctx.domain
        name = company_name(domain)
        research_task = asyncio.create_task(self._research())
        candidates: "OrderedDict[str, int]" = OrderedDict()

        async def domain_search() -> None:
            # Exactly one successful search whose query is the normalised domain (§4). Deep first;
            # after a refusal or a lost answer retry once more cheaply, never after a success.
            for depth in ("deep", "lite", "lite"):
                outcome, hits = await self._call(SEARCH_COST[depth], lambda d=depth: self.gw.search(domain, d))
                if outcome is Outcome.OK:
                    for hit in hits or []:
                        self._add_search_hit(hit.url, hit.content, candidates)
                    return
                if outcome is Outcome.NOT_SENT and self.ctx.ledger.available < SEARCH_COST["lite"]:
                    return
                await asyncio.sleep(0.2)

        async def named_search(query: str) -> None:
            outcome, hits = await self._call(SEARCH_COST["lite"], lambda: self.gw.search(query, "lite"))
            if outcome is Outcome.OK:
                for hit in hits or []:
                    candidates[hit.url] = candidates.get(hit.url, 0) + 1

        queries = [name, f"{name} CEO", f"{name} headquarters", f"{name} founded", f"{name} employees",
                   f"{name} funding raised", f"{name} legal name"]
        await asyncio.gather(domain_search(), *(named_search(q) for q in queries))

        await self._extract_all(self._rank(candidates), keep=RESEARCH_RESERVE)
        await research_task
        await self._extract_all([u for u in self.out.research_urls if u not in self.out.pages], keep=0)
        return self.out

    def _add_search_hit(self, url: str, content: str, candidates: "OrderedDict[str, int]") -> None:
        if content and content.strip():
            self.out.pages.setdefault(url, Page(url=url, text=content, provider=PROVIDER))
        else:
            candidates[url] = candidates.get(url, 0) + 1

    def _rank(self, candidates: "OrderedDict[str, int]") -> list[str]:
        domain = self.ctx.domain
        order = list(candidates)

        def key(url: str) -> tuple[int, int, int]:
            on_site = 0 if domain in url.lower() else 1
            return (on_site, -candidates[url], order.index(url))

        return [u for u in sorted(order, key=key) if u not in self.out.pages and u.lower().startswith(("http://", "https://"))]

    async def _extract_all(self, urls: list[str], *, keep: int) -> None:
        affordable = max(0, self.ctx.ledger.available - keep) // EXTRACT_COST_PER_URL
        chosen = [u for u in dict.fromkeys(urls) if u not in self.out.pages][:affordable]

        async def one(url: str) -> None:
            outcome, page = await self._call(EXTRACT_COST_PER_URL, lambda: self.gw.extract(url))
            if outcome is Outcome.OK and page is not None and page.text.strip():
                self.out.pages.setdefault(page.url or url, page)

        await asyncio.gather(*(one(u) for u in chosen))

    async def _research(self) -> None:
        query = (
            f"Company profile for the company at {self.ctx.domain}: its legal_name, hq_city, ceo, "
            f"founded_year, headcount_range and funding_total (total equity funding in US dollars)."
        )
        outcome, job = await self._call(RESEARCH_COST, lambda: self.gw.submit_research(query, RESEARCH_SCHEMA))
        if outcome is not Outcome.OK or job is None:
            return
        deadline = self.started + self.timing.research_wait
        status: ResearchStatus | None = None
        while time.monotonic() < deadline and self.ctx.is_current():
            try:
                status = await self.gw.research_status(job)  # polling a run costs nothing (§9)
            except Exception as exc:  # noqa: BLE001
                log.info("research poll failed: %s", type(exc).__name__)
                status = None
            if status is not None and status.state in ("completed", "failed", "cancelled"):
                break
            await asyncio.sleep(self.timing.poll_interval)
        if status is None or status.state != "completed":
            return
        for claim in status.citations:
            if claim.snippet:
                self.out.research_claims.append((claim.url, claim.snippet))
            if claim.url.lower().startswith(("http://", "https://")):
                self.out.research_urls.append(claim.url)


# ------------------------------------------------------------------ decisions
def decide_fields(domain: str, gathered: Gathered) -> dict[str, dict[str, Any]]:
    """Each field is known exactly when some gathered excerpt supports a value (§4, §8)."""
    candidates: dict[str, "OrderedDict[Any, list[dict[str, str]]]"] = {f: OrderedDict() for f in FIELD_NAMES}

    def offer(field_name: str, value: Any, url: str, excerpt: str, provider: str) -> None:
        citations = candidates[field_name].setdefault(value, [])
        if all(c["url"] != url or c["excerpt"] != excerpt for c in citations):
            citations.append({"url": url, "excerpt": excerpt, "provider": provider})

    for page in gathered.pages.values():
        for sentence in page_sentences(page.text):
            for field_name in FIELD_NAMES:
                value = supports(sentence, field_name, domain)
                if value is None:
                    continue
                excerpt = sentence
                if len(excerpt) > EXCERPT_LIMIT:
                    excerpt = short_excerpt(sentence, field_name, domain, value, EXCERPT_LIMIT) or ""
                    if not excerpt:
                        log.warning("supported value %r for %s has no citable excerpt", value, field_name)
                        continue
                offer(field_name, value, page.url, excerpt, page.provider)

    for url, snippet in gathered.research_claims:
        text = snippet.strip()
        if not text or len(text) > EXCERPT_LIMIT or is_header_line(text.splitlines()[0]):
            continue
        for field_name in FIELD_NAMES:
            value = supports(text, field_name, domain)
            if value is not None:
                offer(field_name, value, url, text, PROVIDER)

    fields: dict[str, dict[str, Any]] = {}
    for field_name in FIELD_NAMES:
        options = candidates[field_name]
        if not options:
            fields[field_name] = unknown_field()
            continue
        # several supported values: hold the best-attested one, first seen on a tie (B9)
        value = max(options, key=lambda v: (len(options[v]), -list(options).index(v)))
        fields[field_name] = {"value": value, "status": "known", "citations": options[value][:MAX_CITATIONS]}
    return fields
