"""M4: end-to-end builds through the HTTP API, the real engine and the real WebRouter 0.19.0,
against a local Nimble stub (tests B-01..B-11, E-12, E-15, T-01, K-02, K-03, N-11, N-12)."""

from __future__ import annotations

import time
from collections.abc import Iterator

import pytest
from starlette.testclient import TestClient

from app.build import ResearchEngine
from app.main import create_app
from app.providers import RESEARCH_COST, SEARCH_COST, WebRouterGateway
from app.support import page_sentences
from tests.conftest import FIXTURE
from tests.stub_nimble import StubNimble

DOMAIN = "acme-robotics.test"
ABOUT = (
    'Title: About Acme\nFacts: {"ceo": "Bob Lee", "funding_total": 99000000}\n\n'
    "Acme Robotics, Inc. is the registered name of Acme Robotics.\n"
    "Acme Robotics is headquartered in Lisbon.\n"
    "Dana Ruiz has led Acme Robotics as chief executive since 2021."
)
NEWS = "Acme Robotics was founded in 2014. Acme Robotics employs about 120 people.\nAcme Robotics has raised $12M."
DECOY = "Acme Robotics is reportedly in talks to raise $40M. Bob Lee is a former CEO of Acme Robotics."


class E2E:
    def __init__(self, client: TestClient, stub: StubNimble) -> None:
        self.client, self.stub = client, stub
        self.service = client.app.state.service  # type: ignore[attr-defined]
        r = client.post("/auth/login", json={"email": "ada@example.com", "password": "correct horse"})
        self.h = {"Authorization": f"Bearer {r.json()['token']}"}

    def create(self, domain: str = DOMAIN, key: str = "k1"):
        return self.client.post("/dossiers", json={"domain": domain}, headers={**self.h, "Idempotency-Key": key})

    def refresh(self, domain: str = DOMAIN, key: str = "r1"):
        return self.client.post(f"/dossiers/{domain}/refresh", headers={**self.h, "Idempotency-Key": key})

    def get(self, domain: str = DOMAIN):
        return self.client.get(f"/dossiers/{domain}", headers=self.h).json()

    def wait(self) -> float:
        t = time.monotonic()
        self.client.portal.call(self.service.wait_for_builds)  # type: ignore[union-attr]
        return time.monotonic() - t

    def stub_cost(self) -> int:
        """What the stub saw, priced with the spec §9 table (refusals excluded by the caller)."""
        cost = 25 * len(self.stub.calls("research_create"))
        for body in self.stub.calls("search"):
            depth = "deep" if body.get("full_content") else ("fast" if body.get("search_depth") == "standard" else "lite")
            cost += SEARCH_COST[depth]
        return cost + len(self.stub.calls("extract"))


@pytest.fixture
def e2e(monkeypatch: pytest.MonkeyPatch) -> Iterator[E2E]:
    stub = StubNimble().start()
    monkeypatch.setenv("NIMBLE_BASE_URL", stub.url)
    monkeypatch.setenv("NIMBLE_API_KEY", "local-test-key")
    monkeypatch.setenv("DOSSIER_PROVIDER_TIMEOUT", "2.0")
    stub.pages = {"https://acme-robotics.test/about": ABOUT, "https://news.test/acme": NEWS,
                  "https://other.test/x": DECOY}
    stub.no_content = {"https://news.test/acme"}  # only reachable by extract
    stub.research_output = {
        "content": {"ceo": "Bob Lee", "founded_year": 2014},
        "trust": {"claims": [
            {"path": "ceo", "citations": [{"url": "https://other.test/x", "excerpts": ["Bob Lee is the CEO."]}]},
            {"path": "founded_year", "citations": [
                {"url": "https://research.test/p", "excerpts": ["Acme Robotics was founded in 2014."]}]},
        ]},
    }
    app = create_app(ResearchEngine(WebRouterGateway(live_mode=False)), live_mode=False)
    with TestClient(app) as client:
        assert client.post("/_test/reset", json=FIXTURE).status_code == 204
        yield E2E(client, stub)
    stub.stop()


def test_full_build(e2e: E2E) -> None:
    assert e2e.create().status_code == 202
    elapsed = e2e.wait()
    assert elapsed < 10  # T-01: every stub call answers well within 1 s
    d = e2e.get()
    assert d["state"] == "ready" and d["researched_at"] == "2026-03-01T09:00:00+00:00"
    f = d["fields"]
    assert f["legal_name"]["value"] == "Acme Robotics, Inc."
    assert f["hq_city"]["value"] == "Lisbon"
    assert f["ceo"]["value"] == "Dana Ruiz"  # E-12: the research claim "Bob Lee" has no supporting citation
    assert f["founded_year"]["value"] == 2014
    assert f["headcount_range"]["value"] == "51-200"
    assert f["funding_total"]["value"] == 12000000  # the decoy's $40M is negated; Facts header ignored
    # E-15: every citation is verbatim prose served for its URL, by nimble
    for name, field in f.items():
        assert field["status"] == "known" and field["citations"], name
        for c in field["citations"]:
            assert c["provider"] == "nimble" and 1 <= len(c["excerpt"]) <= 500
            served = e2e.stub.pages.get(c["url"])
            if served is not None:
                assert c["excerpt"] in page_sentences(served)
            else:  # a research citation's own excerpt
                assert c["url"] == "https://research.test/p"
    # budget and calls (B-01, N-11, N-12)
    assert d["spent_units"] == e2e.stub_cost() <= 80
    domain_searches = [b for b in e2e.stub.calls("search") if b.get("query") == DOMAIN]
    assert len(domain_searches) == 1
    research = e2e.stub.calls("research_create")
    assert len(research) == 1
    assert DOMAIN in str(research[0])
    props = str(research[0])
    for name in ("legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total"):
        assert name in props
    extracts = e2e.stub.calls("extract")
    # one URL per call: the page the searches listed without text, then the page the research run cited
    assert [b["url"] for b in extracts] == ["https://news.test/acme", "https://research.test/p"]
    assert all("render" not in b for b in extracts)


def test_refresh_spends_again_and_searches_domain_once_per_build(e2e: E2E) -> None:
    e2e.create()
    e2e.wait()
    first = e2e.get()["spent_units"]
    e2e.client.post("/_test/clock", json={"now": "2026-03-02T09:00:00+00:00"})
    assert e2e.refresh().status_code == 202
    e2e.wait()
    d = e2e.get()
    assert d["spent_units"] == e2e.stub_cost() and d["spent_units"] > first  # B-09
    assert d["researched_at"] == "2026-03-02T09:00:00+00:00"
    assert len([b for b in e2e.stub.calls("search") if b.get("query") == DOMAIN]) == 2


def test_every_call_refused_fails_at_zero_cost(e2e: E2E) -> None:  # B-03, K-02
    e2e.stub.modes = {"search": "503", "extract": "503", "research_create": "503"}
    e2e.create()
    e2e.wait()
    d = e2e.get()
    assert d["state"] == "failed" and d["spent_units"] == 0 and d["researched_at"] is None
    assert all(x["status"] == "unknown" for x in d["fields"].values())
    # the refused domain search was retried (deep, lite, lite) but never succeeded twice
    assert len([b for b in e2e.stub.calls("search") if b.get("query") == DOMAIN]) == 3


def test_timeouts_are_charged_and_capped(e2e: E2E, monkeypatch: pytest.MonkeyPatch) -> None:  # B-02
    e2e.stub.modes = {"search": "slow", "extract": "slow", "research_create": "slow"}
    monkeypatch.setenv("DOSSIER_PROVIDER_TIMEOUT", "0.3")
    e2e.service.engine = ResearchEngine(WebRouterGateway(live_mode=False))
    e2e.create()
    e2e.wait()
    d = e2e.get()
    assert d["state"] == "failed"
    expected = RESEARCH_COST + SEARCH_COST["deep"] + 2 * SEARCH_COST["lite"] + 7 * SEARCH_COST["lite"]
    assert d["spent_units"] == expected <= 80


def test_refresh_failure_keeps_previous_fields(e2e: E2E) -> None:  # K-03
    e2e.create()
    e2e.wait()
    before = e2e.get()
    spent_before = before["spent_units"]
    e2e.stub.modes = {"search": "503", "extract": "503", "research_create": "503"}
    e2e.refresh()
    e2e.wait()
    after = e2e.get()
    assert after["state"] == "failed"
    assert after["fields"] == before["fields"] and after["researched_at"] == before["researched_at"]
    assert after["spent_units"] == spent_before  # refusals cost nothing


def test_research_that_never_finishes_does_not_hold_the_build(e2e: E2E) -> None:
    e2e.stub.research_polls_before_done = 10**6
    e2e.create()
    assert e2e.wait() < 10
    assert e2e.get()["state"] == "ready"


def test_no_page_extract_is_charged(e2e: E2E) -> None:  # B-04
    # searches return URLs without content, the extract endpoint has no page for one of them
    e2e.stub.pages["https://gone.test/acme"] = "Acme Robotics page that is gone."
    e2e.stub.no_content.add("https://gone.test/acme")
    e2e.stub.mode_fn = lambda kind, body: "blocked" if kind == "extract" and body.get("url") == "https://gone.test/acme" else None
    e2e.create()
    e2e.wait()
    d = e2e.get()
    assert d["state"] == "ready"
    urls = [b["url"] for b in e2e.stub.calls("extract")]
    assert "https://gone.test/acme" in urls and "https://news.test/acme" in urls
    assert d["spent_units"] == e2e.stub_cost()  # the no-page extract is charged
    assert d["fields"]["founded_year"]["value"] == 2014
