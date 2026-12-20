"""M1: health, reset, clock, auth, error envelope, conventions (checklist A1-A4, A9; tests C-, A-, N-13)."""

from __future__ import annotations

from tests.conftest import FIXTURE, Api


def err(r, status: int, code: str) -> None:
    assert r.status_code == status, r.text
    assert r.headers["content-type"] == "application/json; charset=utf-8"
    body = r.json()
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)


def test_health(api: Api) -> None:
    r = api.client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
    assert r.headers["content-type"] == "application/json; charset=utf-8"


def test_unknown_route_uses_envelope(api: Api) -> None:
    err(api.client.get("/nope"), 404, "not_found")


# ---------------------------------------------------------------- reset
def test_seeded_users_log_in_with_fixture_ids(api: Api) -> None:
    r = api.client.post("/auth/login", json={"email": "bob@example.com", "password": "correct horse"})
    assert r.status_code == 200
    assert r.json()["user_id"] == "u_bob"
    assert r.json()["display_name"] == "Bob"
    assert r.json()["token"]


def test_reset_duplicate_email_is_422_and_changes_nothing(api: Api) -> None:
    bad = {"now": "2026-03-01T09:00:00+00:00", "users": [
        {"id": "a", "email": "x@example.com", "password": "p", "display_name": "A"},
        {"id": "b", "email": "X@example.com", "password": "p", "display_name": "B"},
    ]}
    err(api.client.post("/_test/reset", json=bad), 422, "validation_failed")
    api.token()  # the old fixture still works


def test_reset_validation(api: Api) -> None:
    err(api.client.post("/_test/reset", json={"users": []}), 422, "validation_failed")
    err(api.client.post("/_test/reset", json={"now": 5}), 400, "malformed_request")
    err(api.client.post("/_test/reset", json={"now": "2026-03-01T09:00:00"}), 422, "validation_failed")
    err(api.client.post("/_test/reset", content=b"{nope"), 400, "malformed_request")
    err(api.client.post("/_test/reset", json=[1]), 400, "malformed_request")


def test_reset_clears_signed_up_users_and_tokens(api: Api) -> None:
    r = api.client.post("/auth/signup", json={"email": "c@example.com", "password": "12345678", "display_name": "C"})
    token = r.json()["token"]
    old = api.token()
    api.reset()
    err(api.client.post("/auth/login", json={"email": "c@example.com", "password": "12345678"}), 401, "unauthenticated")
    err(api.client.get("/dossiers", headers=api.headers(token)), 401, "unauthenticated")
    err(api.client.get("/dossiers", headers=api.headers(old)), 401, "unauthenticated")


# ---------------------------------------------------------------- clock
def test_clock_rules(api: Api) -> None:
    c = api.client
    assert c.post("/_test/clock", json={"now": "2026-03-01T09:00:00+00:00"}).status_code == 204  # equal: ok
    assert c.post("/_test/clock", json={"now": "2026-03-01T09:30:00+00:00"}).status_code == 204
    err(c.post("/_test/clock", json={"now": "2026-03-01T09:29:59+00:00"}), 422, "validation_failed")
    err(c.post("/_test/clock", json={"now": "2026-03-01T10:00:00"}), 422, "validation_failed")
    err(c.post("/_test/clock", json={"now": 17}), 400, "malformed_request")
    err(c.post("/_test/clock", json={}), 422, "validation_failed")
    # an earlier time expressed in another offset is still earlier
    err(c.post("/_test/clock", json={"now": "2026-03-01T10:29:00+01:00"}), 422, "validation_failed")
    assert api.service.clock.now().isoformat() == "2026-03-01T09:30:00+00:00"


def test_reset_sets_clock_even_backwards(api: Api) -> None:
    api.client.post("/_test/clock", json={"now": "2027-01-01T00:00:00+00:00"})
    api.reset({**FIXTURE, "now": "2026-01-01T00:00:00+02:00"})
    assert api.service.clock.now().isoformat() == "2026-01-01T00:00:00+02:00"


# ----------------------------------------------------------------- auth
def test_signup_and_login(api: Api) -> None:
    c = api.client
    r = c.post("/auth/signup", json={"email": "a@example.com", "password": "correct horse", "display_name": "Ada"})
    assert r.status_code == 201
    body = r.json()
    assert set(body) == {"user_id", "display_name", "token"}
    assert len(body["user_id"]) <= 64
    r2 = c.post("/auth/login", json={"email": "a@example.com", "password": "correct horse"})
    assert r2.status_code == 200 and r2.json()["user_id"] == body["user_id"]
    # both tokens stay valid
    assert c.get("/dossiers", headers=api.headers(body["token"])).status_code == 200
    assert c.get("/dossiers", headers=api.headers(r2.json()["token"])).status_code == 200


def test_signup_errors(api: Api) -> None:
    c = api.client
    ok = {"email": "z@example.com", "password": "12345678", "display_name": "Z"}
    err(c.post("/auth/signup", json={**ok, "email": "ada@example.com"}), 409, "email_taken")
    err(c.post("/auth/signup", json={**ok, "email": "ADA@example.com"}), 409, "email_taken")
    err(c.post("/auth/signup", json={**ok, "password": "1234567"}), 422, "validation_failed")
    err(c.post("/auth/signup", json={**ok, "email": "a@"}), 422, "validation_failed")
    err(c.post("/auth/signup", json={**ok, "email": "no-at-sign"}), 422, "validation_failed")
    err(c.post("/auth/signup", json={**ok, "display_name": ""}), 422, "validation_failed")
    err(c.post("/auth/signup", json={**ok, "display_name": "x" * 101}), 422, "validation_failed")
    assert c.post("/auth/signup", json={**ok, "display_name": "x" * 100}).status_code == 201
    err(c.post("/auth/signup", json={"email": "q@example.com", "password": "12345678"}), 422, "validation_failed")
    err(c.post("/auth/signup", json={**ok, "password": 12345678}), 400, "malformed_request")
    err(c.post("/auth/signup", content=b"not json"), 400, "malformed_request")


def test_login_errors(api: Api) -> None:
    c = api.client
    err(c.post("/auth/login", json={"email": "ada@example.com", "password": "wrong horse"}), 401, "unauthenticated")
    err(c.post("/auth/login", json={"email": "who@example.com", "password": "correct horse"}), 401, "unauthenticated")


def test_bearer_token_required(api: Api) -> None:
    c = api.client
    err(c.get("/dossiers"), 401, "unauthenticated")
    err(c.get("/dossiers", headers={"Authorization": "Bearer nope"}), 401, "unauthenticated")
    err(c.get("/dossiers", headers={"Authorization": "Basic abc"}), 401, "unauthenticated")
    err(c.get("/dossiers/acme.test"), 401, "unauthenticated")
    # 401 wins over a missing Idempotency-Key (§6)
    err(c.post("/dossiers", json={"domain": "acme.test"}), 401, "unauthenticated")
    err(c.post("/dossiers/acme.test/refresh"), 401, "unauthenticated")


def test_passwords_are_hashed(api: Api) -> None:
    for user in api.service.state.users.values():
        assert user.password_hash.startswith("scrypt$")
        assert "correct horse" not in user.password_hash
