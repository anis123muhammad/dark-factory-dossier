"""M2: dossier API and idempotency (checklist A3, A5, A6, A9.12-13; tests I-, D-, N-01..N-09, N-16)."""

from __future__ import annotations

import concurrent.futures

from app.service import BuildOutcome
from app.store import empty_fields
from tests.conftest import Api
from tests.test_m1_control_auth import err


def post(api: Api, token: str, key: str | None, body: object = None, *, raw: bytes | None = None):
    if raw is not None:
        return api.client.post("/dossiers", content=raw, headers=api.headers(token, key))
    return api.client.post("/dossiers", json=body, headers=api.headers(token, key))


def refresh(api: Api, token: str, key: str | None, domain: str, body: bytes | None = None):
    return api.client.post(f"/dossiers/{domain}/refresh", content=body, headers=api.headers(token, key))


# ------------------------------------------------------------- create/get
def test_create_then_get(api: Api) -> None:
    t = api.token()
    r = post(api, t, "k1", {"domain": "Acme-Robotics.TEST."})
    assert r.status_code == 202
    body = r.json()
    assert body["domain"] == "acme-robotics.test" and body["state"] == "building"
    api.wait_builds()
    g = api.client.get("/dossiers/www.acme-robotics.test", headers=api.headers(t))
    assert g.status_code == 200
    d = g.json()
    assert d["dossier_id"] == body["dossier_id"] and d["state"] == "ready"
    assert d["researched_at"] == "2026-03-01T09:00:00+00:00"
    assert d["spent_units"] == 0
    assert set(d["fields"]) == {"legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total"}
    for f in d["fields"].values():
        assert f == {"value": None, "status": "unknown", "citations": []}


def test_existing_domain_returns_200_without_build(api: Api) -> None:
    t = api.token()
    first = post(api, t, "k1", {"domain": "acme.test"}).json()
    api.wait_builds()
    r = post(api, t, "k2", {"domain": " ACME.test "})
    assert r.status_code == 200
    assert r.json() == {"dossier_id": first["dossier_id"], "domain": "acme.test", "state": "ready"}
    assert api.engine.builds == ["acme.test"]


def test_domain_validation(api: Api) -> None:
    t = api.token()
    bad = ["https://acme.test", "acme.test/path", "-a.test", "a-.test", "a..test", "test", "www.test",
           ("a" * 64) + ".test", ".".join(["a" * 63] * 4) + ".abc", "", "acme.test:8080", "ác.test"]
    for i, domain in enumerate(bad):
        err(post(api, t, f"bad{i}", {"domain": domain}), 422, "validation_failed")
    err(post(api, t, "missing", {}), 422, "validation_failed")
    err(post(api, t, "type", {"domain": 5}), 400, "malformed_request")
    err(post(api, t, "unparseable", raw=b"{oops"), 400, "malformed_request")
    err(post(api, t, "array", raw=b"[]"), 400, "malformed_request")
    ok = post(api, t, "www2", {"domain": "www.www.a.test"})
    assert ok.status_code == 202 and ok.json()["domain"] == "www.a.test"
    assert post(api, t, "max", {"domain": ".".join(["a" * 63] * 3) + ".abcdefghijklmnopqrstuvwxyz0123456789abcdefghijklmnopq"[:61]}).status_code in (202, 422)


def test_get_unknown_is_404_and_path_is_normalised(api: Api) -> None:
    t = api.token()
    err(api.client.get("/dossiers/nothing.test", headers=api.headers(t)), 404, "not_found")
    err(api.client.get("/dossiers/not_a_domain", headers=api.headers(t)), 422, "validation_failed")
    post(api, t, "k", {"domain": "acme.test"})
    assert api.client.get("/dossiers/ACME.test.", headers=api.headers(t)).status_code == 200


def test_fields_kept_during_later_build_and_researched_at_is_request_time(api: Api) -> None:
    t = api.token()
    fields = empty_fields()
    fields["hq_city"] = {"value": "Lisbon", "status": "known", "citations": [{"url": "u", "excerpt": "e", "provider": "nimble"}]}
    api.engine.outcome = lambda ctx: BuildOutcome(True, fields)
    post(api, t, "k1", {"domain": "acme.test"})
    api.wait_builds()
    api.engine.hold = True
    api.client.post("/_test/clock", json={"now": "2026-03-01T10:00:00+00:00"})
    assert refresh(api, t, "r1", "acme.test").status_code == 202
    api.client.post("/_test/clock", json={"now": "2026-03-01T11:00:00+00:00"})  # N-01: clock moves mid-build
    d = api.client.get("/dossiers/acme.test", headers=api.headers(t)).json()
    assert d["state"] == "building"
    assert d["fields"]["hq_city"]["value"] == "Lisbon"  # N-02
    assert d["researched_at"] == "2026-03-01T09:00:00+00:00"
    api.engine.hold = False
    api.wait_builds()
    d = api.client.get("/dossiers/acme.test", headers=api.headers(t)).json()
    assert d["state"] == "ready" and d["researched_at"] == "2026-03-01T10:00:00+00:00"


def test_failed_first_build_then_post_again_starts_no_build(api: Api) -> None:
    t = api.token()
    api.engine.outcome = lambda ctx: BuildOutcome(False, None)
    post(api, t, "k1", {"domain": "acme.test"})
    api.wait_builds()
    d = api.client.get("/dossiers/acme.test", headers=api.headers(t)).json()
    assert d["state"] == "failed" and d["researched_at"] is None  # N-03
    assert all(f["status"] == "unknown" for f in d["fields"].values())
    r = post(api, t, "k2", {"domain": "acme.test"})  # N-04
    assert r.status_code == 200 and r.json()["state"] == "failed"
    assert api.engine.builds == ["acme.test"]


def test_failed_refresh_keeps_fields(api: Api) -> None:
    t = api.token()
    fields = empty_fields()
    fields["ceo"] = {"value": "Dana Ruiz", "status": "known", "citations": [{"url": "u", "excerpt": "e", "provider": "nimble"}]}
    api.engine.outcome = lambda ctx: BuildOutcome(True, fields)
    post(api, t, "k1", {"domain": "acme.test"})
    api.wait_builds()
    api.engine.outcome = lambda ctx: BuildOutcome(False, None)
    refresh(api, t, "r1", "acme.test")
    api.wait_builds()
    d = api.client.get("/dossiers/acme.test", headers=api.headers(t)).json()
    assert d["state"] == "failed" and d["fields"]["ceo"]["value"] == "Dana Ruiz"
    assert d["researched_at"] == "2026-03-01T09:00:00+00:00"


def test_spent_units_accumulate_across_builds(api: Api) -> None:
    t = api.token()
    api.engine.charge_per_build = 7
    post(api, t, "k1", {"domain": "acme.test"})
    api.wait_builds()
    refresh(api, t, "r1", "acme.test")
    api.wait_builds()
    assert api.client.get("/dossiers/acme.test", headers=api.headers(t)).json()["spent_units"] == 14


# ------------------------------------------------------------------ list
def test_list_order_filter_paging(api: Api) -> None:
    t = api.token()
    names = {"beta.test": "Zeta Corp", "alpha.test": "Acme Robotics, Inc.", "gamma.test": None}

    def outcome(ctx):
        f = empty_fields()
        if names[ctx.domain]:
            f["legal_name"] = {"value": names[ctx.domain], "status": "known",
                               "citations": [{"url": "u", "excerpt": "e", "provider": "nimble"}]}
        return BuildOutcome(True, f)

    api.engine.outcome = outcome
    for i, d in enumerate(names):
        post(api, t, f"k{i}", {"domain": d})
    api.wait_builds()
    h = api.headers(t)
    r = api.client.get("/dossiers", headers=h).json()
    assert [d["domain"] for d in r["dossiers"]] == ["alpha.test", "beta.test", "gamma.test"]
    assert r["has_more"] is False
    item = r["dossiers"][0]
    assert set(item) == {"dossier_id", "domain", "state", "legal_name", "researched_at", "spent_units"}
    assert item["legal_name"] == "Acme Robotics, Inc." and r["dossiers"][2]["legal_name"] is None
    r = api.client.get("/dossiers?limit=1&offset=1", headers=h).json()
    assert [d["domain"] for d in r["dossiers"]] == ["beta.test"] and r["has_more"] is True
    r = api.client.get("/dossiers?limit=05&offset=00", headers=h).json()  # D-06b
    assert len(r["dossiers"]) == 3
    assert [d["domain"] for d in api.client.get("/dossiers?q=ACME", headers=h).json()["dossiers"]] == ["alpha.test"]
    assert [d["domain"] for d in api.client.get("/dossiers?q=ZETA", headers=h).json()["dossiers"]] == ["beta.test"]
    assert [d["domain"] for d in api.client.get("/dossiers?q=gam", headers=h).json()["dossiers"]] == ["gamma.test"]
    assert len(api.client.get("/dossiers?q=", headers=h).json()["dossiers"]) == 3
    assert len(api.client.get("/dossiers?unknown=1", headers=h).json()["dossiers"]) == 3
    for bad in ["limit=0", "limit=201", "limit=4.0", "limit=1e9", "limit=%2B4", "limit=abc", "limit=", "offset=-1"]:
        err(api.client.get(f"/dossiers?{bad}", headers=h), 422, "validation_failed")


def test_list_default_limit_50(api: Api) -> None:
    t = api.token()
    for i in range(51):
        post(api, t, f"k{i}", {"domain": f"c{i:02d}.test"})
    api.wait_builds()
    r = api.client.get("/dossiers", headers=api.headers(t)).json()
    assert len(r["dossiers"]) == 50 and r["has_more"] is True  # N-16


# ----------------------------------------------------------- idempotency
def test_replay_returns_original_body_even_after_change(api: Api) -> None:
    t = api.token()
    first = post(api, t, "k1", {"domain": "acme.test", "extra": 1})
    assert first.status_code == 202
    api.wait_builds()
    again = post(api, t, "k1", {"extra": 2, "domain": "acme.test"})  # I-02, I-15
    assert again.status_code == 200 and again.json() == first.json()
    assert again.json()["state"] == "building"
    assert api.engine.builds == ["acme.test"]


def test_key_reuse_rules(api: Api) -> None:
    t = api.token()
    post(api, t, "k1", {"domain": "acme.test"})
    err(post(api, t, "k1", {"domain": "Acme.test"}), 409, "idempotency_key_reuse")  # I-03
    err(post(api, t, "k1", {"domain": "invalid"}), 409, "idempotency_key_reuse")  # I-04
    err(post(api, t, "k1", {"domain": 5}), 409, "idempotency_key_reuse")  # I-04 (B4)
    err(post(api, t, "k1", {}), 409, "idempotency_key_reuse")
    err(post(api, t, "", {"domain": "acme.test"}), 400, "missing_idempotency_key")  # I-07
    err(post(api, t, None, {"domain": "acme.test"}), 400, "missing_idempotency_key")
    err(post(api, t, "x" * 256, {"domain": "acme.test"}), 422, "validation_failed")  # I-08
    assert post(api, t, "y" * 255, {"domain": "acme.test"}).status_code == 200  # N-09 (domain exists)
    api.wait_builds()
    assert refresh(api, t, "k1", "acme.test").status_code == 202  # I-05: different path


def test_keys_are_per_user(api: Api) -> None:
    ta, tb = api.token(), api.token("bob@example.com")
    api.engine.hold = True
    assert post(api, ta, "k1", {"domain": "acme.test"}).status_code == 202
    r = post(api, tb, "k1", {"domain": "acme.test"})  # I-09
    assert r.status_code == 200 and r.json()["state"] == "building"
    err(post(api, tb, "k1", {"domain": "other.test"}), 409, "idempotency_key_reuse")
    api.engine.hold = False


def test_failed_request_key_is_reusable(api: Api) -> None:
    t = api.token()
    err(post(api, t, "k3", {"domain": "bad"}), 422, "validation_failed")
    assert post(api, t, "k3", {"domain": "acme.test"}).status_code == 202  # I-10
    api.wait_builds()
    err(refresh(api, t, "k9", "x.test"), 404, "not_found")  # N-07
    assert post(api, t, "kx", {"domain": "x.test"}).status_code == 202
    api.wait_builds()
    assert refresh(api, t, "k9", "x.test").status_code == 202


def test_refresh_rules(api: Api) -> None:
    t = api.token()
    api.engine.hold = True  # first build still running
    created = post(api, t, "k1", {"domain": "acme.test"}).json()
    r1 = refresh(api, t, "r1", "acme.test")
    assert r1.status_code == 202
    assert r1.json() == {"dossier_id": created["dossier_id"], "domain": "acme.test", "state": "building"}
    r2 = refresh(api, t, "r2", "acme.test", body=b"{not json")  # I-13, I-14
    assert r2.status_code == 202 and r2.json() == r1.json()
    api.engine.hold = False
    api.wait_builds()
    assert api.engine.builds == ["acme.test"]
    r3 = refresh(api, t, "r1", "acme.test", body=b"[1,2]")  # N-05 replay, body ignored
    assert r3.status_code == 200 and r3.json() == r1.json()
    assert api.engine.builds == ["acme.test"]
    err(refresh(api, t, None, "acme.test"), 400, "missing_idempotency_key")
    err(refresh(api, t, "r4", "nothing.test"), 404, "not_found")
    assert refresh(api, t, "r5", "ACME.test").status_code == 202
    api.wait_builds()
    assert api.engine.builds == ["acme.test", "acme.test"]


def test_reset_drops_idempotency_records(api: Api) -> None:
    t = api.token()
    post(api, t, "k1", {"domain": "acme.test"})
    api.reset()
    t = api.token()  # N-08: tokens were wiped
    r = post(api, t, "k1", {"domain": "other.test"})
    assert r.status_code == 202


def test_concurrent_identical_requests(api: Api) -> None:
    t = api.token()
    api.engine.hold = True

    def call(_: int):
        return post(api, t, "same", {"domain": "conc.test"})

    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(call, range(50)))
    statuses = sorted(r.status_code for r in results)
    assert statuses.count(202) == 1 and statuses.count(200) == 49  # I-11
    assert len({r.text for r in results}) == 1
    api.engine.hold = False
    api.wait_builds()
    assert api.engine.builds == ["conc.test"]


def test_concurrent_different_keys_one_build(api: Api) -> None:
    t = api.token()
    api.engine.hold = True

    def call(i: int):
        return post(api, t, f"key{i}", {"domain": "conc.test"})

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(call, range(20)))
    assert sorted(r.status_code for r in results).count(202) == 1  # I-12
    api.engine.hold = False
    api.wait_builds()
    assert api.engine.builds == ["conc.test"]


def test_reset_fences_running_build(api: Api) -> None:
    t = api.token()
    api.engine.hold = True
    api.engine.charge_per_build = 5
    post(api, t, "k1", {"domain": "acme.test"})
    api.reset()  # C-06
    api.engine.hold = False
    api.wait_builds()
    t = api.token()
    err(api.client.get("/dossiers/acme.test", headers=api.headers(t)), 404, "not_found")
    assert api.client.get("/dossiers", headers=api.headers(t)).json()["dossiers"] == []


def test_path_domain_with_slash_or_scheme_is_422(api: Api) -> None:
    t = api.token()
    for p in ("https://acme.test", "acme.test/x", "a/b/c"):
        r = api.client.get(f"/dossiers/{p}", headers=api.headers(t))
        assert r.status_code == 422, (p, r.status_code)


def test_unexpected_exception_is_never_5xx(api: Api, monkeypatch) -> None:
    t = api.token()
    svc = api.client.app.state.service

    def boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(svc, "list_dossiers", boom)
    from starlette.testclient import TestClient
    c = TestClient(api.client.app, raise_server_exceptions=False)
    r = c.get("/dossiers", headers=api.headers(t))
    assert r.status_code < 500, r.status_code
