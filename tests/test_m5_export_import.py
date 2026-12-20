"""M5: export / import (spec §10; tests X-01..X-07, N-15) and mixed concurrency (K-01)."""

from __future__ import annotations

import concurrent.futures
import json

from starlette.testclient import TestClient

from app.main import create_app
from app.service import BuildOutcome
from app.store import empty_fields
from tests.conftest import FIXTURE, Api, FakeEngine
from tests.test_m1_control_auth import err


def known_fields():
    f = empty_fields()
    f["ceo"] = {"value": "Dana Ruiz", "status": "known",
                "citations": [{"url": "https://acme.test/a", "excerpt": "Acme CEO Dana Ruiz.", "provider": "nimble"}]}
    return f


def build_one(api: Api) -> tuple[str, dict]:
    api.engine.outcome = lambda ctx: BuildOutcome(True, known_fields())
    api.engine.charge_per_build = 9
    t = api.token()
    created = api.client.post("/dossiers", json={"domain": "acme.test"}, headers=api.headers(t, "k1"))
    assert created.status_code == 202
    api.wait_builds()
    return t, created.json()


def test_export_shape_and_roundtrip_after_reset(api: Api) -> None:  # X-01, X-07
    t, created = build_one(api)
    before = api.client.get("/dossiers/acme.test", headers=api.headers(t)).json()
    exported = api.client.get("/_test/export")
    assert exported.status_code == 200
    data = exported.json()
    assert data["track"] == "dossier" and data["format_version"] == 1 and isinstance(data["state"], dict)
    assert "correct horse" not in exported.text  # A-07: hashes only
    clock_before = api.service.clock.now()
    api.reset()
    builds_before = len(api.engine.builds)
    assert api.client.post("/_test/import", json=data).status_code == 204
    assert api.service.clock.now() == clock_before
    after = api.client.get("/dossiers/acme.test", headers=api.headers(t)).json()  # old token still works
    assert after == before
    assert len(api.engine.builds) == builds_before  # no build, no provider call
    replay = api.client.post("/dossiers", json={"domain": "acme.test"}, headers=api.headers(t, "k1"))
    assert replay.status_code == 200 and replay.json() == created  # original 202 body
    assert api.client.post("/auth/login", json={"email": "ada@example.com", "password": "correct horse"}).status_code == 200


def test_import_into_dirty_instance_removes_its_data(api: Api) -> None:  # X-02, X-03
    t, _ = build_one(api)
    data = api.client.get("/_test/export").json()
    engine2 = FakeEngine()
    with TestClient(create_app(engine2, live_mode=False)) as other:
        other.post("/_test/reset", json={"now": "2026-05-01T00:00:00+00:00", "users": [
            {"id": "u_zed", "email": "zed@example.com", "password": "pw123456", "display_name": "Zed"}]})
        zed = other.post("/auth/login", json={"email": "zed@example.com", "password": "pw123456"}).json()["token"]
        assert other.post("/_test/import", json=data).status_code == 204
        assert other.post("/_test/import", json=data).status_code == 204  # twice: no duplicates
        h_old = {"Authorization": f"Bearer {t}"}
        assert other.get("/dossiers/acme.test", headers=h_old).status_code == 200
        assert len(other.get("/dossiers", headers=h_old).json()["dossiers"]) == 1
        err(other.get("/dossiers", headers={"Authorization": f"Bearer {zed}"}), 401, "unauthenticated")
        err(other.post("/auth/login", json={"email": "zed@example.com", "password": "pw123456"}), 401, "unauthenticated")
        # a failed key stays reusable; a completed one still replays
        r = other.post("/dossiers", json={"domain": "acme.test"}, headers={**h_old, "Idempotency-Key": "k1"})
        assert r.status_code == 200
        assert clock_equal(other, "2026-05-01T00:00:00+00:00")


def clock_equal(client: TestClient, iso: str) -> bool:
    return client.app.state.service.clock.now().isoformat() == iso  # type: ignore[attr-defined]


def test_import_validation_changes_nothing(api: Api) -> None:  # X-04
    t, _ = build_one(api)
    good = api.client.get("/_test/export").json()
    err(api.client.post("/_test/import", content=b"{nope"), 400, "malformed_request")
    cases = [
        {**good, "track": "exposure"},
        {**good, "format_version": 2},
        {**good, "format_version": True},
        {k: v for k, v in good.items() if k != "state"},
        {**good, "state": {"users": "nope"}},
        {**good, "state": {**good["state"], "dossiers": [{"id": "d", "domain": "BAD DOMAIN"}]}},
    ]
    for case in cases:
        err(api.client.post("/_test/import", json=case), 422, "validation_failed")
    assert api.client.get("/dossiers/acme.test", headers=api.headers(t)).status_code == 200


def test_export_mid_build_holds_pre_build_dossier(api: Api) -> None:  # X-05
    api.engine.hold = True
    api.engine.charge_per_build = 4
    t = api.token()
    api.client.post("/dossiers", json={"domain": "first.test"}, headers=api.headers(t, "k1"))
    data = api.client.get("/_test/export").json()
    d = data["state"]["dossiers"][0]
    assert d["state"] == "failed" and d["researched_at"] is None and d["spent_units"] == 0
    assert all(f["status"] == "unknown" for f in d["fields"].values())
    api.engine.hold = False
    api.wait_builds()
    # a later build running at export time: exported as its last completed build
    api.engine.outcome = lambda ctx: BuildOutcome(True, known_fields())
    api.client.post("/dossiers/first.test/refresh", headers=api.headers(t, "r1"))
    api.wait_builds()
    done = api.client.get("/dossiers/first.test", headers=api.headers(t)).json()
    api.engine.hold = True
    api.client.post("/dossiers/first.test/refresh", headers=api.headers(t, "r2"))
    snap = api.client.get("/_test/export").json()["state"]["dossiers"][0]
    assert snap["state"] == "ready" and snap["fields"] == done["fields"] and snap["spent_units"] == done["spent_units"]
    api.engine.hold = False
    api.wait_builds()
    api.client.post("/_test/import", json={"track": "dossier", "format_version": 1,
                                           "state": api.client.get("/_test/export").json()["state"]})


def test_export_is_a_snapshot(api: Api) -> None:  # X-06
    t, _ = build_one(api)
    snap = api.client.get("/_test/export").json()
    frozen = json.dumps(snap, sort_keys=True)
    api.client.post("/dossiers", json={"domain": "new.test"}, headers=api.headers(t, "k2"))
    api.wait_builds()
    assert json.dumps(snap, sort_keys=True) == frozen


def test_reset_after_import_clears_everything(api: Api) -> None:  # N-15
    build_one(api)
    data = api.client.get("/_test/export").json()
    api.client.post("/_test/import", json=data)
    api.reset({**FIXTURE, "users": []})
    assert api.service.state.dossiers == {} and api.service.state.tokens == {} and api.service.state.idem == {}


def test_mixed_concurrent_requests_no_5xx(api: Api) -> None:  # K-01, A-08
    t = api.token()
    api.engine.hold = False

    def work(i: int) -> int:
        kind = i % 5
        if kind == 0:
            return api.client.post("/auth/login", json={"email": "ada@example.com", "password": "correct horse"}).status_code
        if kind == 1:
            return api.client.post("/dossiers", json={"domain": f"c{i % 7}.test"},
                                   headers=api.headers(t, f"key{i}")).status_code
        if kind == 2:
            return api.client.get("/dossiers", headers=api.headers(t)).status_code
        if kind == 3:
            return api.client.get(f"/dossiers/c{i % 7}.test", headers=api.headers(t)).status_code
        return api.client.post(f"/dossiers/c{i % 7}.test/refresh", headers=api.headers(t, f"r{i}")).status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as pool:
        statuses = list(pool.map(work, range(200)))
    assert all(s < 500 for s in statuses), statuses
    api.wait_builds()
    listed = api.client.get("/dossiers", headers=api.headers(t)).json()["dossiers"]
    assert len({d["domain"] for d in listed}) == len(listed)  # one dossier per domain
