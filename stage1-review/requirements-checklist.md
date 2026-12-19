# Dossier Stage 1: consolidated technical requirements checklist

Status: v2.2 DRAFT for owner review (adds the approved WebRouter 0.19.0 configuration, section C5, A8.10 to A8.13; v2.1 snapshot in `v2.1/`) (v1 kept in `v1/`; changes listed in `CHANGELOG.md`). Revised after the Dossier Builder's Task #4 review and the owner's instructions. The Independent Reviewer's audit (task #5) is NOT done (Reviewer hit its usage quota), so this version is not independently audited. No implementation has started.
Source of truth: official spec `band-ai/sf-buildathon-2026` `challenges/dossier/spec/stage-1.md` (680 lines, sha256 `2be81175bdafd36b8c6eb47f3467e0046b717d26d877bca9b382687dd45a2d43`). Section numbers (§) refer to it.
Inputs: `builder-report.md` (Dossier Builder) and `reviewer-report.md` (Independent Reviewer), preserved verbatim. Tags: [B] raised by Builder, [R] raised by Reviewer, [B+R] both.

## A. Mandatory requirements (stated in the spec; not ambiguous)

### A1. Delivery and runtime (§2, §3)
- [ ] A1.1 Deliver an HTTP service, a `Dockerfile` and a `RUN.md` whose command builds and starts it with no manual setup (§2).
- [ ] A1.2 Runs from one container with `-e PORT=<port>` and a port mapping; listens on `0.0.0.0`, default 8080 (§2, §3.1). No compose at run time.
- [ ] A1.3 All runtime assets and dependencies are inside the image; at run time the only outbound network is the provider endpoints (§2).
- [ ] A1.4 `GET /health` returns 200 `{"status":"ok"}` within 60 s of start and makes no provider call (§3.2).
- [ ] A1.5 Limits: 2 vCPU, 3 GiB, up to 50 concurrent requests, 5 s per request (10 s for `/_test/reset`, export, import) (§2, §10).
- [ ] A1.6 Every provider request goes through `web_router` (package `webrouter`; spec says `>=0.12.0`, owner approved exact pin `webrouter==0.19.0`, see C5), in-process or from a Python helper inside the container. No other route to a provider (§2). Nimble alone must be enough; Tavily is optional (§2).
- [ ] A1.7 Env vars: `PORT`, `NIMBLE_API_KEY`, `NIMBLE_BASE_URL`, `TAVILY_API_KEY`, `TAVILY_BASE_URL`. Tavily base URL goes to WebRouter via `provider_config={"tavily": {"api_base_url": ...}}` (§2).
- [ ] A1.8 Must not use source code, API docs or schemas of existing products in this domain (§intro).

### A2. Control endpoints, clock, conventions (§3.3 to §3.5, §10)
- [ ] A2.1 `POST /_test/reset` (no auth): replaces ALL state with the fixture, returns 204; repeatable; a running build must not change post-reset state. Duplicate fixture emails → 422, state unchanged (§3.3, §4).
- [ ] A2.2 Fixture needs `now`; seeded users can log in immediately and `user_id` equals the fixture `id` (§4, §6).
- [ ] A2.3 `POST /_test/clock` (no auth): 204; `now` is RFC 3339 with offset; a `now` earlier than the current clock → 422, nothing changes. The clock moves only via reset/clock calls and is frozen between them. Every stored or returned timestamp comes from this clock (§3.4).
- [ ] A2.4 `GET /_test/export` → 200 `{track:"dossier", format_version:1, state:{...}}`; `POST /_test/import` → 204, atomic full replacement, no provider calls, clock untouched. Bad JSON → 400; missing fields, wrong track/version or invalid state → 422 with the destination unchanged (§10).
- [ ] A2.5 Export/import preserve: accounts and password hashes, bearer tokens, dossier ids/states/fields/citations/`researched_at`/`spent_units`, all completed idempotency bodies and responses; failed keys stay reusable. Identities and timestamps are not regenerated (§10).
- [ ] A2.6 Export taken mid-build holds the dossier as before that build; after import it is in its last completed state, or `failed` with six `unknown` fields if none completed (§10).
- [ ] A2.7 Unknown body fields and unknown query params are ignored; IDs are opaque strings of at most 64 chars; timestamps carry an explicit offset (§3.5).

### A3. Errors and validation (§4, §5)
- [ ] A3.1 Every 4xx/5xx body is `{"error":{"code":..., "message":...}}` with the specified status and code (§5). Codes: `malformed_request` 400, `missing_idempotency_key` 400, `unauthenticated` 401, `not_found` 404, `idempotency_key_reuse` 409, `email_taken` 409, `validation_failed` 422.
- [ ] A3.2 Wrong JSON type or unparseable body → 400; right type but invalid value → 422 (§5).
- [ ] A3.3 Integer query params are plain decimal digits only (`1e9`, `4.0`, `+4` → 422); `limit` 1 to 200, `offset` ≥ 0, `Idempotency-Key` 1 to 255 chars (§5).
- [ ] A3.4 Domain normalisation: trim, lowercase, drop one trailing `.`, drop one leading `www.`; then valid host (2+ labels of 1 to 63 chars `a-z0-9-`, not starting/ending with `-`, ≤ 253 total). URLs with scheme or path → 422. Responses carry the normalised domain (§4).
- [ ] A3.5 No 5xx under concurrent load or when a provider returns an error (§5).

### A4. Auth (§6)
- [ ] A4.1 `POST /auth/signup` → 201 `{user_id, display_name, token}`; duplicate email 409 `email_taken`; password < 8 chars, bad `local@domain` email, empty or > 100 char `display_name` → 422.
- [ ] A4.2 `POST /auth/login` → 200; wrong password or unknown email → 401 `unauthenticated`.
- [ ] A4.3 All other endpoints (except `/health`, `/_test/*`, the two above) need a bearer token; missing or invalid → 401, even if the idempotency key is also missing. Tokens never expire; multiple tokens per account.
- [ ] A4.4 Passwords stored with bcrypt/scrypt/Argon2 or equivalent; no plaintext storage (§6). "No plaintext in an export" is derived from §6 plus §10 ("hashed-password login"), not stated verbatim.

### A5. Dossier API (§4, §8)
- [ ] A5.1 `POST /dossiers` `{domain}`: new → 202 `{dossier_id, domain, state:"building"}`; existing → 200 with current state and no build; missing or invalid domain → 422. Concurrent requests for one domain create one dossier and one build whatever their keys.
- [ ] A5.2 `GET /dossiers/{domain}` returns `dossier_id, domain, state, researched_at, spent_units, fields` (all six, always); unknown dossier → 404. Before the first `ready` build every field is `unknown`; during a later build, fields are those of the last `ready` build; `researched_at` is null until a build is `ready`.
- [ ] A5.3 `POST /dossiers/{domain}/refresh`: 202; no dossier → 404; refresh during a running build starts no second build and returns 202 with the same body; always re-researches; spend counts toward `spent_units`.
- [ ] A5.4 `GET /dossiers?q&limit&offset`: ordered by domain ascending; `q` is a case-insensitive substring of domain or `legal_name`, empty `q` lists all; `has_more`; default limit 50.
- [ ] A5.5 Field shapes: `legal_name`, `hq_city`, `ceo` strings; `founded_year` and `funding_total` integers; `headcount_range` one of 8 fixed ranges. `status` is `known` iff value not null; a known field has ≥ 1 citation `{url, excerpt, provider}`; unknown means `value:null, citations:[]`.
- [ ] A5.6 `state` is `building` while a build runs, otherwise the latest build's outcome (`ready` or `failed`). A failed build (no provider call succeeded) leaves fields as they were. One build at a time per dossier.

### A6. Idempotency (§7), applies to `POST /dossiers` and `POST /dossiers/{domain}/refresh`
- [ ] A6.1 Key is required (absent or empty → 400) and scoped per authenticated user.
- [ ] A6.2 Replay = same user, same method, same path, same JSON body (key order and whitespace ignored; unknown fields ignored) → 200 with the original body, no build, no provider call, even after the dossier changed. Refresh ignores any body.
- [ ] A6.3 Same key, different body → 409. Same key on a different path is a new request. `Acme-Robotics.test` vs `acme-robotics.test` in path or body are different requests.
- [ ] A6.4 A key whose first use failed with 4xx is treated as first use.
- [ ] A6.5 Concurrent identical requests with an unused key: exactly one gets the normal response, the rest get 200 with the same body; effect happens once.
- [ ] A6.6 Order of checks: see A9.12 (the spec states only that auth 401 comes before a missing key 400, and that a claimed key is resolved after the body parses as a JSON object and before field validation; the rest is derived).

### A7. Evidence, citations and support (§1, §4, Appendix A)
- [ ] A7.1 Every asserted value cites ≥ 1 excerpt that a provider actually served and that supports the value; no invented, reworded or mismatched citation.
- [ ] A7.2 Excerpt: copied character for character from the served text (whitespace runs may collapse to one space), 1 to 500 chars, from prose only (never header lines, never `Facts:`).
- [ ] A7.3 Support is decided only by Appendix A rules A.1 to A.5 (single sentence; names the company by domain or by first-label name; has a statement phrase; no negating phrase; at least one value in the field's format and every such value normalises to the same V).
- [ ] A7.4 On a `ready` build a field is `known` exactly when the evidence supports a value; research claims count only if their own citation passes Appendix A; if several values are supported, hold one and cite only excerpts for that value.
- [ ] A7.5 Appendix A mechanics to implement literally: sentence split (legal-form suffixes such as `Inc.` do not end a sentence), whole-word case-insensitive phrase matching, capitalised/uppercase words incl. non-ASCII letters, number and amount grammar, headcount to range mapping, funding scale conversion, whole-dollar rule.

### A8. Providers, cost, build behaviour (§8, §9)
- [ ] A8.1 Cost table (units): nimble search lite 1 / fast 5 / deep 15; tavily search 8 / 16 / 16; nimble extract 1 per URL; tavily extract 2 per URL; nimble research run 25 at start (polling is free).
- [ ] A8.2 Per build: spend never exceeds 80 units; stop before the next call would exceed it and finish with what was gathered.
- [ ] A8.3 Charging: provider-refused call (error status) costs 0; a call whose answer never arrives (timeout or connection failure) costs full units; an extract that returns no page still costs; nimble extract must not set `render`; a search returns at most 10 results.
- [ ] A8.4 Every build makes exactly one successful (non-error) search whose query is exactly the normalised domain; other searches use other queries.
- [ ] A8.5 A research request names the company by domain in its query and uses the six field names as output-schema property names.
- [ ] A8.6 `spent_units` totals all calls by all builds for that dossier.
- [ ] A8.7 Timing: if every provider call answers within 1 s, the build ends within 10 s. Against live providers do not abandon a call that has waited under 30 s, do not stop gathering for time within the first 120 s, and end `ready` or `failed` within 300 s.
- [ ] A8.8 Only the two write endpoints make provider calls.
- [ ] A8.9 Concurrency: behaves like some serial order (§11).

- [ ] A8.10 `webrouter==0.19.0` exact pin, Python >=3.11 (owner-approved; C5).
- [ ] A8.11 Nimble `max_retries=0`; any retry is the service's own, after reserving units (C5).
- [ ] A8.12 Explicit float `timeout`; for live Nimble never give up on a call waiting under 30 s (spec §8); one URL per extract call (C5).
- [ ] A8.13 Refused / unanswered / no-page classification on the type of `ProviderError.original`, `DeadlineExceededError`, `ExtractFailedError`; never on `.kind` alone (C5).

### A9. Additions from the Builder's Task #4 review (verified against the spec file)
- [ ] A9.1 Build time: a build's time is "the clock's time when the request that started it was received" (§8). `researched_at` equals that request time, not the completion time.
- [ ] A9.2 The 30 s / 120 s / 300 s rules apply only "Against the live providers (`NIMBLE_BASE_URL` unset, or its host `sdk.nimbleway.com`)" (§8). Otherwise only the 1 s → 10 s rule applies.
- [ ] A9.3 Page text: a text may begin with header lines `Name: value` (name is a capitalised word or several joined by `-`); the header ends at the first empty line; everything after is prose; a text whose first line is not a header line has no header and is all prose (§4). Only the `Facts:` header is defined, and it is informative only.
- [ ] A9.4 Citation `url` is the URL of the page the excerpt was served for, and `provider` is the provider that served it (§4). A string value is written as the supporting excerpt writes it, without surrounding whitespace.
- [ ] A9.5 Requests and responses are `application/json; charset=utf-8` (§3.5).
- [ ] A9.6 `GET /dossiers` item shape: `dossier_id, domain, state, legal_name, researched_at, spent_units`; `legal_name` is the field value or null; `offset` defaults to 0 (§8).
- [ ] A9.7 Import: "removes all previous destination data and credentials"; repeating an import "restores the exported state without duplicating anything"; reset clears all state including imported state; no dependency on the source process, files, volume, port or network address (§10).
- [ ] A9.8 Clock: before the first reset it follows the system time; reset sets it to the fixture `now` (§3.4).
- [ ] A9.9 "The live submission and optional live judging provide a working Nimble key only" (§2): Tavily must never be required.
- [ ] A9.10 `POST /_test/reset` "must be enabled in the delivered image" and needs no authentication (§3.3).
- [ ] A9.11 Out of scope: contact data, people search, any field beyond the six (§1).
- [ ] A9.12 Check order on the idempotent paths (partly DERIVED): auth (401) → missing or empty key (400) → for `POST /dossiers` only, body parses as a JSON object (400) → claimed key (409) → field validation (422). Refresh ignores its body, so it has no parse step. Where the key-length 422 sits is not stated by the spec. Spec-stated: 401 before a missing key (§6); claimed key resolved after the body parses as a JSON object and before field validation (§7). Derived, not stated: the position of the missing-key 400 relative to the malformed-body 400.
- [ ] A9.13 A second `POST /dossiers` for an existing domain returns 200 with the current state, including `failed`, and starts no build. Only refresh starts a new build.

## B. Ambiguities needing clarification (with a proposed default)

| # | Ambiguity (spec text) | Raised by | Proposed default if unanswered |
|---|---|---|---|
| B1 | Evidence is "every page that some search … returns, with its full text", yet lite/fast searches return only snippet or truncated body (§4 vs §9). Does a snippet count as evidence? Can snippets contain headers? | B+R | Treat any served text (snippet, body, extract) as citable text; cite only whole sentences. |
| B2 | MOSTLY RESOLVED: only searches "that a provider answers without an error" count (§4); a timed-out search was never answered, so it does not count. How the grader counts it remains open (C3). | B | Retry within the 80-unit budget until one answered search for the domain query exists |
| B3 | `spent_units` and `researched_at` in an export taken mid-build: do already-spent units of the running build count (§8 vs §10)? | B+R | Export pre-build values (spec text); in-flight spend dropped. |
| B4 | RESOLVED: a claimed key with a different body, including `{"domain":5}`, gives 409. L388 resolves a claimed key "after the body has parsed as a JSON object and the caller is authenticated … before field validation", and §5 defines 409 as "Key already used by this caller with a different request body". A wrong type with an UNclaimed key is 400. | B | Resolved by the spec text (reading confirmed by the Builder; not graded yet) |
| B5 | RESOLVED: refresh "takes no body; any body sent to it is ignored" (§7), so malformed JSON or an array there gets 202 (or the 200 replay). | R | Settled by the spec |
| B6 | Clock before the first reset: "follows the system time" vs "stands still between calls"; does `POST /_test/clock` before any reset freeze it? | B+R | Freeze from the first clock call. |
| B7 | Output offset: echo the fixture's offset or use UTC? (implementer choice; §3.5 accepts any explicit offset, not blocking) | B | Use the offset of the last `now` set. |
| B8 | A partial-sentence substring of a page sentence can pass "single sentence"; must a citation be a whole page sentence (§4, A.1)? | B | Cite whole sentences within one line. |
| B9 | Several supported values: which one wins ("holds one of them")? | B | Most-cited, then first seen; deterministic. |
| B10 | RESOLVED: "An amount that does not come to a whole number of dollars is not a value" (A.5), so it counts neither as "at least one value" nor in "every value" of A.2 rule 5. | B | Settled by the spec |
| B11 | Citation `url` after redirects (implementer choice, not blocking). `ExtractedDocument.url` is the URL Nimble echoes back as resolved, not necessarily the one requested (WebRouter 0.12.0 `nimble.py`). | B | Use the URL WebRouter returns. |
| B12 | Auth details unspecified: email case-folding and trimming, whitespace-only `display_name`, max password length, fixture validation beyond duplicate email. | B+R | Case-insensitive unique email; reject whitespace-only name; cap password at a safe length. |
| B13 | RESOLVED for `05`: §5 says integer query params are "written as plain decimal digits", so `05` is valid (= 5). Precedence among 422/400/404 is not stated (see A9.12 for the order we can derive). | R | `05` accepted; order per A9.12 |
| B14 | Appendix A gaps: `Inc.` merges adjacent sentences; `legal_name` cannot contain lowercase connectors or digits; `ceo` takes titles ("President Dana Ruiz") and drops names after capitalised lead-ins ("Since January Dana Ruiz …"); `2,014` as a year; `St.` splits. | R, B | Implement literally per the appendix; do not "fix" them. |
| B14a | Only `2,014` as a year is genuinely open (whether comma-grouped digits count as a four-digit year); the other B14 items are literal consequences of Appendix A (Builder, verified). | R, B | Implement literally; treat `2,014` per A.4's number grammar and record the choice |
| B15 | The evidence is unbounded but the budget is 80 units: how large is the mock corpus per company? | B | Unknown; see C4. |

## C. WebRouter and Nimble information (researched from official sources; nothing invented)

Sources read: PyPI metadata for `webrouter` (project links: docs.webrouter.net, github.com/Nimbleway/webrouter) and the source of the `webrouter` 0.12.0 wheel (the spec's minimum, sha256 `d3735f8c60deab685af0f14784f263b77a62b4924b5c4e3b93b9eb2a32117b7a`), downloaded to a temp folder outside the project, read only, never executed. Every "0.12.0" fact below comes from that source. The Nimble SDK and the live Nimble service were NOT inspected.

### C1. Facts verified in WebRouter 0.12.0 source
- [x] Sync client `WebRouter(provider="nimble", provider_config={...})` and async `AsyncWebRouter`. Default provider is `auto`; pass `"nimble"` for Nimble. `provider_config` is a dict keyed by provider name (spec's Tavily form fits).
- [x] `search(query, *, provider, max_results, search_depth, include_domains, exclude_domains, country, locale, recency, effort, provider_options, budget)` returns `SearchResponse(provider, query, results, answer, request_id, raw)`. `SearchResult` has `url, title, description (snippet), content (fullest text available), score, published_date, extra`. `search_depth` is `"lite" | "fast" | "deep"`.
- [x] Nimble depth mapping: `lite` → Nimble `lite`; `fast` → `standard`; `deep` → `standard` with `full_content=True`. So spec §9 depth levels map one-to-one onto these three values.
- [x] Docs for depth: `lite` is a snippet of about 500 characters, `fast` a truncated body of a few thousand characters, `deep` the whole page.
- [x] `extract(urls, *, provider, format, profile, provider_options, budget)` returns `ExtractResponse(provider, documents, failures, request_id, raw)`. Several URLs can partly succeed: failures are in `failures`; if nothing came back it RAISES. The Nimble extract provider fetches ONE URL per call (payload uses `urls[0]`), so N URLs means N calls.
- [x] A Nimble extract whose `status` is not `success` (for example blocked) arrives as HTTP 200 and is returned as a `failures` entry, not an exception. That is the "answered with no page" case spec §9 says still costs.
- [x] Nimble extract default `format` is `html`; pass `format="markdown"` for markdown. `render` is not a normalised parameter and nimble.py never sets it; the spec's "does not set `render`" holds as long as `provider_options` is not used to add it.
- [x] `research(query, *, provider, output_schema, records, effort, include_domains, exclude_domains, timeout=600.0, provider_options, budget)` BLOCKS until done. `submit_research(...)` returns a `ResearchJob` (poll with `status()`, block with `result()`). `ResearchResponse` has `provider, query, answer, structured, citations, outcome, request_id, raw`. `Citation` has `url, title, snippet, field, extra`. Nimble run states: `queued, running, completed, failed, cancelled`. Effort levels `low, medium, high, max`.
- [x] The research `snippet` is documented as "the passage the backend quoted from the page, when it quoted one". Nothing says it is a verbatim substring of text a provider served. Spec §4 therefore needs us to re-check every research claim with Appendix A against served page text, as both agents advised.
- [x] Errors (`web_router.exceptions`): `WebRouterError` base; `ProviderError(provider, message, original=...)` for "the backend itself failed" (original SDK/HTTP exception on `.original` and `__cause__`); `DeadlineExceededError`; `ResearchTimeoutError` (carries the job id); `ConfigurationError`; `UnsupportedParameterError`; and others.
- [x] Timeouts in 0.12.0: `search`/`extract` have NO `timeout=` argument. A per-call limit is set with the context manager `call_deadline(seconds)` in `web_router.providers._deadline` (not exported at package top level; documented as experimental). Under a deadline the Nimble SDK retries are turned off (`max_retries=0`). Without one, the SDK's own defaults apply. `research` has its own `timeout`.
- [x] Package version reality: PyPI's latest `webrouter` is 0.19.0 (0.12.0 to 0.19.0 all exist). The README says "Developer preview: the API may change before 1.0", and its quickstart already shows `search(..., timeout=10)` and `extract(..., timeout=30)`, which 0.12.0 does not have. The spec installs `webrouter>=0.12.0` with no upper bound, so an unpinned install gets 0.19.0, not the version read here.

### C2. Still unknown or unverified (needs a decision or more documentation)
- [x] Which WebRouter version to pin: DECIDED by the owner, `webrouter==0.19.0`. See C5.
- [x] RESOLVED (source + mock, see C5 and webrouter-version-findings.md): How to tell, in code, a provider that REFUSED with an error status (cost 0) from a call whose answer never arrived (full cost). Source shows both surface as `ProviderError` with `.original` set; which `.original` types mean which (HTTP status error vs timeout vs connection error) was not traced into the Nimble SDK. Needs the SDK source or a live/mocked test.
- [x] RESOLVED (180 s read, 5 s connect, max_retries 2; mock-confirmed 3 requests, C5): SDK default timeout and retry behaviour without `call_deadline` (needed for the "do not give up on a call waiting under 30 s" rule). Not read (Nimble SDK).
- [ ] Whether `content` returned by a `lite`/`fast` search can include header lines, and whether `deep` returns the full page text with headers (the spec's Pages section describes headers; a mock corpus may serve them). Unknown until seen in the mock.
- [ ] Whether the research structured output nests as `structured["ceo"]` etc. and how `Citation.field` attributes a source to one field. 0.12.0 says `field` is a JSON path into `structured` "when the backend attributes per field". Real Nimble output was not observed.
- [ ] Whether WebRouter reports per-call cost. Source mentions prices tables (`prices.py`), not traced. The spec's own table (§9) is what we must follow regardless.
- [ ] `ExtractedDocument.url` is the URL Nimble echoes as resolved, so a citation `url` may differ from the requested URL (see B11). In a multi-URL extract, per-URL provider errors and deadline errors are folded into `failures` strings, so refused, timed-out and no-page cases can look alike; telling refused from unanswered probably needs one extract call per URL and `.original`, plus the Nimble SDK source or a test against the mock (found by the Builder, `base.py` and `nimble.py`).
- [ ] Whether one router instance is safe for concurrent builds (the async class exists; thread-safety of the sync one not verified).
- [ ] Python version: wheel requires Python 3.11 or later (0.19.0 metadata: `>=3.11`); the stage folder's dependency manifest itself was not available to us.

### C5. Approved WebRouter 0.19.0 configuration (owner approval; sources: Builder Tasks #6 and #7, Coordinator mock test)
Full detail: `webrouter-0.19.0-config.md`, `webrouter-version-findings.md`, `mock-test/`, `builder-task6-report.md`, `builder-task7-report.md`.
VERIFIED BY MOCK RUN (local stub, dummy key, 0.12.0 and 0.19.0):
- [x] Defaults: a 503 or dropped connection = 3 requests per logical call; `provider_config={"nimble": {"max_retries": 0}}` = 1 (both versions).
- [x] Research create: retried (3 runs, 75 units) on 0.12.0; one request on 0.19.0.
- [x] 0.19.0 errors: refused = `NimbleStatusError` (status_code set); closed connection = `NimbleConnectionError`; read timeout = `NimbleTimeoutError` (kind timeout); 503 and closed connection both have kind `upstream`, so never classify on `.kind` alone.
- [x] 200 extract with non-success status: 0.19.0 `ExtractFailedError` (original None, call_errors empty); 0.12.0 `ProviderError` original None. Answered, no page: charge.
- [x] `extract(..., timeout=s)` on 0.19.0 raises `DeadlineExceededError` after s seconds; 0.12.0 raises TypeError. `search(timeout=)` on 0.19.0 raised `BudgetExceededError` before any request once latency was learned.
- [x] A float `timeout` works for all calls; an `httpx.Timeout` object worked for search/extract but `submit_research` raised TypeError.
VERIFIED IN SOURCE ONLY (not run): connect default 5 s; retry statuses 408/409/429/5xx; provider_config key path; research polls keep retries.
ASSUMPTIONS / UNVERIFIED (the five open uncertainties):
- [ ] U1 How the grader counts retries and what its mock returns for a refusal and a no-page extract (the stub shapes are ours).
- [ ] U2 Live Nimble behaviour, including real research polling and field/citation shape; nothing live was called.
- [ ] U3 0.19.0 "redirects raise an error": not triggered against any mock.
- [ ] U4 Whether the connect timeout must be >= 30 s for the live-provider rule (spec §8): Builder's reading; a float timeout cannot set connect separately.
- [ ] U5 An unexplained 28 s first call on 0.19.0 (extract/400, first call in a fresh process); not reproduced.

### C3. Grader and mock environment (cannot be answered from documentation)
- [ ] How the mock provider counts "exactly one domain search" and whether it inspects `render`.
- [ ] Mock corpus size per company, and whether snippets and `fast` bodies include header lines.
- [ ] How the harness starts the image: §2 says "The image must run on its own with `-e PORT=<port>` and a port mapping", so `docker run` with those; host architecture is unknown.

### C4. Items from the v1 list that the spec actually settles (removed from the unknowns)
- Live latency figures (searches over 10 s, research about a minute) are stated in §8.
- Behaviour when Tavily is absent: §2 says it must not prevent research while Nimble answers, and only a Nimble key is provided live (§2).

## D. Items both agents agree on (high confidence)
Literal Appendix A engine; atomic pre-dispatch budget reservation (timeouts still cost); one successful domain search per build; idempotency check order and raw-casing rule; epoch fencing so late provider results are dropped after reset/import; verbatim prose citations only, never `Facts:`; re-validate research claims; open questions on mid-build export and pre-reset clock.

## E. Items raised by only one agent (to confirm)
- Builder only: B1 evidence vs budget scale, B2, B8, B9, B10, B11, ID collisions with fixture ids (`u_1`), password-hash cost under the 5 s limit.
- Reviewer only: WebRouter-only enforcement and dual timeout profiles, B5, B14 details, leading zeros in query ints, an acceptance-check list.
