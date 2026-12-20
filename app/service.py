"""Service core: users, dossiers, idempotency and build lifecycle (spec §3, §6, §7, §8).

Every state change happens synchronously (no `await` between reading and writing the
store), so on the single asyncio loop the requests behave as if run one at a time (§11).
Background builds are fenced by `epoch` and by their `BuildHandle`: after a reset or an
import, or once superseded, a build can no longer write anything.
"""

from __future__ import annotations

import asyncio
import json
import logging
import secrets
from dataclasses import dataclass
from typing import Any, Protocol

from app import auth
from app.budget import BudgetLedger
from app.clock import Clock, format_ts
from app.errors import (
    ApiError,
    email_taken,
    idempotency_key_reuse,
    malformed,
    missing_idempotency_key,
    not_found,
    unauthenticated,
    validation,
)
from app.store import (
    STATE_BUILDING,
    STATE_FAILED,
    STATE_READY,
    BuildHandle,
    Dossier,
    IdemRecord,
    State,
    User,
    email_key,
    empty_fields,
)
from app.validation import check_present, check_types, is_email, normalise_domain, parse_rfc3339

log = logging.getLogger("dossier")


@dataclass
class BuildOutcome:
    """What a build produced: `ok` is False when none of its provider calls succeeded."""

    ok: bool
    fields: dict[str, dict[str, Any]] | None


class BuildContext:
    """What a running build may touch: its domain, its budget, and charging its dossier."""

    def __init__(self, service: "Service", dossier: Dossier, handle: BuildHandle) -> None:
        self._service = service
        self._dossier = dossier
        self._handle = handle
        self.domain = dossier.domain
        self.ledger = BudgetLedger()
        self.live_mode = service.live_mode

    def is_current(self) -> bool:
        return self._service.build_is_current(self._dossier, self._handle)

    def charge(self, units: int) -> None:
        """Add a settled charge to the dossier's `spent_units`, unless the build was fenced off."""
        if units and self.is_current():
            self._dossier.spent_units += units


class BuildEngine(Protocol):
    async def run(self, ctx: BuildContext) -> BuildOutcome: ...


@dataclass
class Result:
    status: int
    body: dict[str, Any] | None


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class Service:
    def __init__(self, engine: BuildEngine, *, live_mode: bool = False) -> None:
        self.engine = engine
        self.live_mode = live_mode
        self.clock = Clock()
        self.state = State()
        self.epoch = 0
        self._tasks: set[asyncio.Task[None]] = set()

    # ------------------------------------------------------------------ ids
    def _new_id(self, prefix: str, taken: set[str] | dict[str, Any]) -> str:
        while True:
            candidate = f"{prefix}_{secrets.token_hex(8)}"
            if candidate not in taken:
                return candidate

    # ------------------------------------------------------------- control
    async def reset(self, body: dict[str, Any]) -> None:
        """Replace all state with the fixture (§3.3). Validated fully before anything changes."""
        if "now" not in body:
            raise validation("now is required")
        if not isinstance(body["now"], str):
            raise malformed("now must be a string")
        now = parse_rfc3339(body["now"])
        raw_users = body.get("users", [])
        if raw_users is None:
            raw_users = []
        if not isinstance(raw_users, list):
            raise malformed("users must be a list")
        fields = ("id", "email", "password", "display_name")
        seen_emails: set[str] = set()
        seen_ids: set[str] = set()
        for item in raw_users:
            if not isinstance(item, dict):
                raise malformed("each user must be an object")
            check_types(item, fields)
            check_present(item, fields)
            if not item["id"] or len(item["id"]) > 64:
                raise validation("user id must be 1 to 64 characters")
            key = email_key(item["email"])
            if key in seen_emails:
                raise validation("two fixture users share an email")
            if item["id"] in seen_ids:
                raise validation("two fixture users share an id")
            seen_emails.add(key)
            seen_ids.add(item["id"])
        hashes = await asyncio.gather(*(auth.hash_password_async(u["password"]) for u in raw_users))
        fresh = State()
        for item, hashed in zip(raw_users, hashes):
            fresh.add_user(User(item["id"], item["email"], item["display_name"], hashed))
        self._replace_state(fresh)
        self.clock.set(now)

    def set_clock(self, body: dict[str, Any]) -> None:
        if "now" not in body:
            raise validation("now is required")
        if not isinstance(body["now"], str):
            raise malformed("now must be a string")
        moment = parse_rfc3339(body["now"])
        if moment < self.clock.now():
            raise validation("now is earlier than the current clock")
        self.clock.set(moment)

    def _replace_state(self, fresh: State) -> None:
        """Swap in new state; every running build is fenced off and cancelled."""
        self.epoch += 1
        for task in list(self._tasks):
            task.cancel()
        self.state = fresh

    # ---------------------------------------------------------------- auth
    async def signup(self, body: dict[str, Any]) -> Result:
        names = ("email", "password", "display_name")
        check_types(body, names)
        check_present(body, names)
        email, password, display_name = body["email"], body["password"], body["display_name"]
        if not is_email(email):
            raise validation("email must be of the form local@domain")
        if len(password) < 8:
            raise validation("password must be at least 8 characters")
        if len(display_name) == 0 or len(display_name) > 100:
            raise validation("display_name must be 1 to 100 characters")
        if email_key(email) in self.state.email_index:
            raise email_taken()
        hashed = await auth.hash_password_async(password)
        state = self.state  # re-read after the await: a reset or a concurrent signup may have happened
        if email_key(email) in state.email_index:
            raise email_taken()
        user = User(self._new_id("u", state.users), email, display_name, hashed)
        state.add_user(user)
        token = auth.new_token()
        state.tokens[token] = user.id
        return Result(201, {"user_id": user.id, "display_name": user.display_name, "token": token})

    async def login(self, body: dict[str, Any]) -> Result:
        names = ("email", "password")
        check_types(body, names)
        check_present(body, names)
        state = self.state
        user_id = state.email_index.get(email_key(body["email"]))
        user = state.users.get(user_id) if user_id else None
        if user is None:
            raise unauthenticated("wrong email or password")
        if not await auth.verify_password_async(body["password"], user.password_hash):
            raise unauthenticated("wrong email or password")
        if self.state is not state or self.state.users.get(user.id) is not user:
            raise unauthenticated("wrong email or password")
        token = auth.new_token()
        state.tokens[token] = user.id
        return Result(200, {"user_id": user.id, "display_name": user.display_name, "token": token})

    # --------------------------------------------------------- idempotency
    def _idem_key(self, key_header: str | None) -> str:
        if key_header is None or key_header == "":
            raise missing_idempotency_key()
        if len(key_header) > 255:
            raise validation("Idempotency-Key must be 1 to 255 characters")
        return key_header

    def _replay(self, user_id: str, path: str, key: str, canon: str) -> Result | None:
        record = self.state.idem.get((user_id, "POST", path, key))
        if record is None:
            return None
        if record.body != canon:
            raise idempotency_key_reuse()
        return Result(200, record.response)

    def _remember(self, user_id: str, path: str, key: str, canon: str, result: Result) -> None:
        assert result.body is not None
        self.state.idem[(user_id, "POST", path, key)] = IdemRecord(canon, result.status, result.body)

    # ------------------------------------------------------------ dossiers
    def create_dossier(self, user_id: str, path: str, key_header: str | None, body: dict[str, Any]) -> Result:
        """POST /dossiers (§8), idempotent per §7. Runs with no await: atomic on the loop."""
        key = self._idem_key(key_header)
        canon = _canonical({"domain": body["domain"]} if "domain" in body else {})
        replay = self._replay(user_id, path, key, canon)
        if replay is not None:
            return replay
        check_types(body, ("domain",))
        check_present(body, ("domain",))
        domain = normalise_domain(body["domain"])
        dossier = self.state.dossiers.get(domain)
        if dossier is None:
            dossier = Dossier(
                id=self._new_id("d", self.state.dossier_ids()),
                domain=domain,
                state=STATE_BUILDING,
                fields=empty_fields(),
                researched_at=None,
                spent_units=0,
            )
            self.state.dossiers[domain] = dossier
            self._start_build(dossier, first=True)
            result = Result(202, self._summary(dossier))
        else:
            result = Result(200, self._summary(dossier))
        self._remember(user_id, path, key, canon, result)
        return result

    def refresh_dossier(self, user_id: str, path: str, key_header: str | None, raw_domain: str) -> Result:
        """POST /dossiers/{domain}/refresh (§8). Any body is ignored (§7)."""
        key = self._idem_key(key_header)
        canon = ""
        replay = self._replay(user_id, path, key, canon)
        if replay is not None:
            return replay
        domain = normalise_domain(raw_domain)
        dossier = self.state.dossiers.get(domain)
        if dossier is None:
            raise not_found("no dossier for this domain")
        if dossier.build is None:
            self._start_build(dossier, first=False)
        result = Result(202, {"dossier_id": dossier.id, "domain": dossier.domain, "state": STATE_BUILDING})
        self._remember(user_id, path, key, canon, result)
        return result

    def get_dossier(self, raw_domain: str) -> dict[str, Any]:
        domain = normalise_domain(raw_domain)
        dossier = self.state.dossiers.get(domain)
        if dossier is None:
            raise not_found("no dossier for this domain")
        return self.dossier_view(dossier)

    def list_dossiers(self, q: str | None, limit: int, offset: int) -> dict[str, Any]:
        needle = (q or "").lower()
        items = []
        for domain in sorted(self.state.dossiers):
            dossier = self.state.dossiers[domain]
            legal_name = dossier.fields["legal_name"]["value"]
            if needle and needle not in domain and not (
                isinstance(legal_name, str) and needle in legal_name.lower()
            ):
                continue
            items.append(dossier)
        page = items[offset : offset + limit]
        return {
            "dossiers": [
                {
                    "dossier_id": d.id,
                    "domain": d.domain,
                    "state": d.state,
                    "legal_name": d.fields["legal_name"]["value"],
                    "researched_at": format_ts(d.researched_at),
                    "spent_units": d.spent_units,
                }
                for d in page
            ],
            "has_more": offset + limit < len(items),
        }

    def _summary(self, dossier: Dossier) -> dict[str, Any]:
        return {"dossier_id": dossier.id, "domain": dossier.domain, "state": dossier.state}

    def dossier_view(self, dossier: Dossier) -> dict[str, Any]:
        return {
            "dossier_id": dossier.id,
            "domain": dossier.domain,
            "state": dossier.state,
            "researched_at": format_ts(dossier.researched_at),
            "spent_units": dossier.spent_units,
            "fields": dossier.fields,
        }

    # -------------------------------------------------------------- builds
    def _start_build(self, dossier: Dossier, *, first: bool) -> None:
        handle = BuildHandle(
            build_id=secrets.token_hex(8),
            epoch=self.epoch,
            started_at=self.clock.now(),
            pre_state=None if first else dossier.state,
            pre_spent=dossier.spent_units,
        )
        dossier.state = STATE_BUILDING
        dossier.build = handle
        task = asyncio.get_running_loop().create_task(self._run_build(dossier, handle))
        handle.task = task
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def build_is_current(self, dossier: Dossier, handle: BuildHandle) -> bool:
        return (
            handle.epoch == self.epoch
            and dossier.build is handle
            and self.state.dossiers.get(dossier.domain) is dossier
        )

    async def _run_build(self, dossier: Dossier, handle: BuildHandle) -> None:
        ctx = BuildContext(self, dossier, handle)
        try:
            outcome = await self.engine.run(ctx)
        except asyncio.CancelledError:
            return
        except Exception:  # a bug in the engine must not leave the dossier building forever
            log.exception("build of %s crashed", dossier.domain)
            outcome = BuildOutcome(ok=False, fields=None)
        self._commit(dossier, handle, outcome)

    def _commit(self, dossier: Dossier, handle: BuildHandle, outcome: BuildOutcome) -> None:
        if not self.build_is_current(dossier, handle):
            return
        if outcome.ok and outcome.fields is not None:
            dossier.fields = outcome.fields
            dossier.researched_at = handle.started_at
            dossier.state = STATE_READY
        else:
            dossier.state = STATE_FAILED
        dossier.build = None

    # ------------------------------------------------------ export / import
    def export_state(self) -> dict[str, Any]:
        """An atomic, read-only snapshot (§10). A dossier mid-build is exported as before that build."""
        state = self.state
        dossiers = []
        for d in state.dossiers.values():
            exported_state, spent = d.state, d.spent_units
            if d.build is not None:
                exported_state = d.build.pre_state or STATE_FAILED
                spent = d.build.pre_spent
            dossiers.append({
                "id": d.id,
                "domain": d.domain,
                "state": exported_state,
                "fields": json.loads(json.dumps(d.fields)),
                "researched_at": format_ts(d.researched_at),
                "spent_units": spent,
            })
        return {
            "track": "dossier",
            "format_version": 1,
            "state": {
                "users": [
                    {"id": u.id, "email": u.email, "display_name": u.display_name, "password_hash": u.password_hash}
                    for u in state.users.values()
                ],
                "tokens": [{"token": t, "user_id": uid} for t, uid in state.tokens.items()],
                "dossiers": dossiers,
                "idempotency": [
                    {"user_id": k[0], "method": k[1], "path": k[2], "key": k[3],
                     "body": r.body, "status": r.status, "response": json.loads(json.dumps(r.response))}
                    for k, r in state.idem.items()
                ],
            },
        }

    def import_state(self, body: dict[str, Any]) -> None:
        """Atomically replace all state with an export of this service (§10); 422 changes nothing."""
        for name in ("track", "format_version", "state"):
            if name not in body:
                raise validation(f"{name} is required")
        if body["track"] != "dossier":
            raise validation("track must be dossier")
        version = body["format_version"]
        if isinstance(version, bool) or version != 1:
            raise validation("format_version must be 1")
        fresh = _parse_state(body["state"])
        self._replace_state(fresh)

    async def wait_for_builds(self) -> None:
        """Test helper: wait until no build is running."""
        while self._tasks:
            await asyncio.gather(*list(self._tasks), return_exceptions=True)


def _parse_state(raw: Any) -> State:
    """Validate an exported `state` and build it; any problem is 422 `validation_failed`."""
    from app.store import FIELD_NAMES

    def bad(why: str) -> ApiError:
        return validation(f"invalid state: {why}")

    def obj(value: Any, what: str) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise bad(f"{what} must be an object")
        return value

    def lst(value: Any, what: str) -> list[Any]:
        if not isinstance(value, list):
            raise bad(f"{what} must be a list")
        return value

    def text(container: dict[str, Any], key: str, what: str, *, max_len: int | None = None) -> str:
        value = container.get(key)
        if not isinstance(value, str) or (max_len is not None and not 0 < len(value) <= max_len):
            raise bad(f"{what}.{key}")
        return value

    state = obj(raw, "state")
    fresh = State()
    for item in lst(state.get("users"), "users"):
        u = obj(item, "user")
        user = User(text(u, "id", "user", max_len=64), text(u, "email", "user"),
                    text(u, "display_name", "user"), text(u, "password_hash", "user"))
        if user.id in fresh.users or user.email_key in fresh.email_index:
            raise bad("duplicate user")
        fresh.add_user(user)
    for item in lst(state.get("tokens"), "tokens"):
        t = obj(item, "token")
        token, user_id = text(t, "token", "token"), text(t, "user_id", "token")
        if user_id not in fresh.users:
            raise bad("token for an unknown user")
        fresh.tokens[token] = user_id
    seen_ids: set[str] = set()
    for item in lst(state.get("dossiers"), "dossiers"):
        d = obj(item, "dossier")
        dossier_id = text(d, "id", "dossier", max_len=64)
        try:
            domain = normalise_domain(text(d, "domain", "dossier"))
        except ApiError as exc:
            raise bad("dossier domain") from exc
        if domain != d["domain"] or domain in fresh.dossiers or dossier_id in seen_ids:
            raise bad("duplicate or unnormalised dossier")
        if d.get("state") not in (STATE_READY, STATE_FAILED):
            raise bad("dossier state")
        spent = d.get("spent_units")
        if isinstance(spent, bool) or not isinstance(spent, int) or spent < 0:
            raise bad("dossier spent_units")
        fields = obj(d.get("fields"), "dossier fields")
        if set(fields) != set(FIELD_NAMES):
            raise bad("dossier fields")
        for f in fields.values():
            f = obj(f, "field")
            if f.get("status") not in ("known", "unknown") or not isinstance(f.get("citations"), list) or "value" not in f:
                raise bad("field shape")
        researched_raw = d.get("researched_at")
        researched = None
        if researched_raw is not None:
            if not isinstance(researched_raw, str):
                raise bad("researched_at")
            try:
                researched = parse_rfc3339(researched_raw)
            except ApiError as exc:
                raise bad("researched_at") from exc
        seen_ids.add(dossier_id)
        fresh.dossiers[domain] = Dossier(dossier_id, domain, d["state"], json.loads(json.dumps(fields)),
                                         researched, spent)
    for item in lst(state.get("idempotency"), "idempotency"):
        r = obj(item, "idempotency record")
        key = (text(r, "user_id", "record"), text(r, "method", "record"), text(r, "path", "record"),
               text(r, "key", "record", max_len=255))
        body = r.get("body")
        status = r.get("status")
        response = r.get("response")
        if not isinstance(body, str) or isinstance(status, bool) or not isinstance(status, int) or not isinstance(response, dict):
            raise bad("idempotency record")
        fresh.idem[key] = IdemRecord(body, status, json.loads(json.dumps(response)))
    return fresh


__all__ = ["ApiError", "BuildContext", "BuildEngine", "BuildOutcome", "Result", "Service"]
