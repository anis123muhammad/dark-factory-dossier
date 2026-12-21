"""M3: WebRouter 0.19.0 adapter, error classification, budget ledger (checklist A8, C5; tests B-, W-)."""

from __future__ import annotations

import asyncio
import importlib.metadata

import pytest

from app.budget import BudgetLedger
from app.providers import Outcome, WebRouterGateway, classify
from tests.stub_nimble import StubNimble


@pytest.fixture
def stub(monkeypatch: pytest.MonkeyPatch):
    s = StubNimble().start()
    monkeypatch.setenv("NIMBLE_BASE_URL", s.url)
    monkeypatch.setenv("NIMBLE_API_KEY", "local-test-key")
    monkeypatch.setenv("DOSSIER_PROVIDER_TIMEOUT", "1.0")
    yield s
    s.stop()


def run(coro):
    return asyncio.run(coro)


def outcome_of(coro_fn) -> tuple[Outcome, object]:
    async def go():
        try:
            return Outcome.OK, await coro_fn()
        except Exception as exc:  # noqa: BLE001
            return classify(exc), exc

    return run(go())


def test_pinned_version() -> None:  # W-01
    assert importlib.metadata.version("webrouter") == "0.19.0"


def test_search_and_extract_parse(stub: StubNimble) -> None:
    stub.pages["https://acme.test/about"] = "Acme was founded in 2014."
    gw = WebRouterGateway(live_mode=False)
    hits = run(gw.search("acme.test", "deep"))
    assert [h.url for h in hits] == ["https://acme.test/about"]
    assert hits[0].content == "Acme was founded in 2014."
    assert stub.calls("search")[0]["full_content"] is True  # deep -> standard + full_content (C1)
    gw2 = WebRouterGateway(live_mode=False)
    page = run(gw2.extract("https://acme.test/about"))
    assert page.text == "Acme was founded in 2014." and page.url == "https://acme.test/about"
    body = stub.calls("extract")[0]
    assert body["url"] == "https://acme.test/about" and "render" not in body  # B-07


@pytest.mark.parametrize("mode,expected", [("400", Outcome.REFUSED), ("503", Outcome.REFUSED),
                                           ("close", Outcome.UNANSWERED), ("slow", Outcome.UNANSWERED)])
def test_search_failures_one_request_each(stub: StubNimble, mode: str, expected: Outcome) -> None:
    stub.modes["search"] = mode  # W-02..W-05
    gw = WebRouterGateway(live_mode=False)
    outcome, _ = outcome_of(lambda: gw.search("acme.test", "lite"))
    assert outcome is expected
    assert len(stub.calls("search")) == 1  # max_retries=0: never 3 requests


def test_extract_no_page_is_charged(stub: StubNimble) -> None:  # W-06
    gw = WebRouterGateway(live_mode=False)
    outcome, _ = outcome_of(lambda: gw.extract("https://acme.test/missing"))
    assert outcome is Outcome.NO_PAGE and outcome.charged
    assert len(stub.calls("extract")) == 1


def test_extract_refused_and_unanswered(stub: StubNimble) -> None:
    gw = WebRouterGateway(live_mode=False)
    stub.modes["extract"] = "503"
    assert outcome_of(lambda: gw.extract("https://acme.test/x"))[0] is Outcome.REFUSED
    stub.modes["extract"] = "close"
    assert outcome_of(lambda: gw.extract("https://acme.test/x"))[0] is Outcome.UNANSWERED


@pytest.mark.parametrize("mode,expected", [("503", Outcome.REFUSED), ("slow", Outcome.UNANSWERED)])
def test_research_create_failures(stub: StubNimble, mode: str, expected: Outcome) -> None:  # W-07, W-09
    stub.modes["research_create"] = mode
    gw = WebRouterGateway(live_mode=False)
    outcome, _ = outcome_of(lambda: gw.submit_research("acme.test profile", {"type": "object"}))
    assert outcome is expected
    assert len(stub.calls("research_create")) == 1  # never 3 runs


def test_research_roundtrip(stub: StubNimble) -> None:
    stub.research_output = {
        "content": {"ceo": "Dana Ruiz"},
        "trust": {"claims": [{"path": "ceo", "citations": [
            {"url": "https://acme.test/team", "excerpts": ["Acme CEO Dana Ruiz leads the team."]}]}]},
    }
    gw = WebRouterGateway(live_mode=False)

    async def go():
        job = await gw.submit_research("acme.test profile", {"type": "object", "properties": {"ceo": {"type": "string"}}})
        for _ in range(10):
            status = await gw.research_status(job)
            if status.state == "completed":
                return status
            await asyncio.sleep(0.05)
        raise AssertionError("research never completed")

    status = run(go())
    assert status.structured == {"ceo": "Dana Ruiz"}
    assert status.citations[0].url == "https://acme.test/team"
    assert status.citations[0].snippet == "Acme CEO Dana Ruiz leads the team."
    create = stub.calls("research_create")[0]
    assert "acme.test" in create.get("query", "") or "acme.test" in str(create)


def test_budget_ledger() -> None:
    ledger = BudgetLedger(80)
    assert ledger.try_reserve(25) and ledger.try_reserve(15)
    assert ledger.available == 40
    ledger.settle(15, 0)  # refused: released
    assert ledger.available == 55 and ledger.committed == 0
    ledger.settle(25, 25)
    assert ledger.committed == 25
    assert ledger.try_reserve(55) and not ledger.try_reserve(1)  # B-05: never past 80
    ledger.settle(55, 55)
    assert ledger.committed == 80 and ledger.available == 0


def test_classify_conservative_default() -> None:
    assert classify(RuntimeError("boom")) is Outcome.UNKNOWN
    assert Outcome.UNKNOWN.charged and not Outcome.REFUSED.charged and not Outcome.NOT_SENT.charged


def test_empty_nimble_base_url_fails_closed(monkeypatch):
    from app.config import nimble_live_mode
    from app.providers import WebRouterGateway

    for value in ("", "   "):
        monkeypatch.setenv("NIMBLE_BASE_URL", value)
        assert nimble_live_mode() is False
        gateway = WebRouterGateway(live_mode=False)
        try:
            gateway._client()
            assert False, "Expected empty NIMBLE_BASE_URL to fail closed"
        except RuntimeError as exc:
            assert "NIMBLE_BASE_URL" in str(exc)
