"""HTTP smoke test against a running service (local uvicorn or the Docker container).

    python -m tests.smoke_http                         # starts the stub and a local uvicorn
    python -m tests.smoke_http --base-url URL --stub-port N --stub-host H
                                                       # service already running (e.g. docker), whose
                                                       # NIMBLE_BASE_URL points at http://H:N (this stub)
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

import httpx

from tests.stub_nimble import StubNimble
from tests.test_m4_build import ABOUT, DECOY, NEWS


def wait_health(base: str, seconds: float = 60) -> float:
    t = time.monotonic()
    while time.monotonic() - t < seconds:
        try:
            if httpx.get(f"{base}/health", timeout=2).status_code == 200:
                return time.monotonic() - t
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    raise SystemExit("service never became healthy")


def check(base: str, stub: StubNimble) -> None:
    c = httpx.Client(base_url=base, timeout=10)
    r = c.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}, r.text
    assert r.headers["content-type"] == "application/json; charset=utf-8"
    fixture = {"now": "2026-03-01T09:00:00+00:00", "users": [
        {"id": "u_ada", "email": "ada@example.com", "password": "correct horse", "display_name": "Ada"}]}
    assert c.post("/_test/reset", json=fixture).status_code == 204
    token = c.post("/auth/login", json={"email": "ada@example.com", "password": "correct horse"}).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    r = c.post("/dossiers", json={"domain": "Acme-Robotics.TEST."}, headers={**h, "Idempotency-Key": "smoke-1"})
    assert r.status_code == 202, r.text
    t = time.monotonic()
    while time.monotonic() - t < 15:
        d = c.get("/dossiers/acme-robotics.test", headers=h).json()
        if d["state"] != "building":
            break
        time.sleep(0.2)
    took = time.monotonic() - t
    assert d["state"] == "ready", d
    values = {k: v["value"] for k, v in d["fields"].items()}
    assert values == {"legal_name": "Acme Robotics, Inc.", "hq_city": "Lisbon", "ceo": "Dana Ruiz",
                      "founded_year": 2014, "headcount_range": "51-200", "funding_total": 12000000}, values
    assert 0 < d["spent_units"] <= 80
    assert c.get("/dossiers", headers=h).json()["dossiers"][0]["legal_name"] == "Acme Robotics, Inc."
    exported = c.get("/_test/export").json()
    assert c.post("/_test/import", json=exported).status_code == 204
    assert c.get("/dossiers/acme-robotics.test", headers=h).json() == d
    assert c.get("/nope").json()["error"]["code"] == "not_found"
    print(f"smoke OK: build {took:.1f}s, spent_units={d['spent_units']}, stub calls={len(stub.requests)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url")
    ap.add_argument("--stub-host", default="127.0.0.1")
    ap.add_argument("--stub-port", type=int, default=0)
    args = ap.parse_args()
    stub = StubNimble(host=args.stub_host if args.base_url else "127.0.0.1", port=args.stub_port).start()
    stub.pages = {"https://acme-robotics.test/about": ABOUT, "https://news.test/acme": NEWS,
                  "https://other.test/x": DECOY}
    stub.no_content = {"https://news.test/acme"}
    proc = None
    try:
        base = args.base_url
        if not base:
            port = 18080
            env = {**os.environ, "PORT": str(port), "NIMBLE_BASE_URL": stub.url, "NIMBLE_API_KEY": "local-test-key"}
            proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.asgi:app", "--host", "127.0.0.1",
                                     "--port", str(port), "--no-access-log"], env=env)
            base = f"http://127.0.0.1:{port}"
        print(f"healthy after {wait_health(base):.1f}s")
        check(base, stub)
    finally:
        if proc is not None:
            proc.terminate()
            proc.wait(timeout=10)
        stub.stop()


if __name__ == "__main__":
    main()
