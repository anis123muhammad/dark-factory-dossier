# Dossier Stage 1: consolidated technical requirements checklist

Status: DRAFT for owner review. No implementation has started.
Source of truth: official spec `band-ai/sf-buildathon-2026` `challenges/dossier/spec/stage-1.md` (680 lines, sha256 `2be81175bdafd36b8c6eb47f3467e0046b717d26d877bca9b382687dd45a2d43`). Section numbers (§) refer to it.
Inputs: `builder-report.md` (Dossier Builder) and `reviewer-report.md` (Independent Reviewer), preserved verbatim. Tags: [B] raised by Builder, [R] raised by Reviewer, [B+R] both.

## A. Mandatory requirements (stated in the spec; not ambiguous)

### A1. Delivery and runtime (§2, §3)
- [ ] A1.1 Deliver an HTTP service, a `Dockerfile` and a `RUN.md` whose command builds and starts it with no manual setup (§2).
- [ ] A1.2 Runs from one container with `-e PORT=<port>` and a port mapping; listens on `0.0.0.0`, default 8080 (§2, §3.1). No compose at run time.
- [ ] A1.3 All runtime assets and dependencies are inside the image; at run time the only outbound network is the provider endpoints (§2).
- [ ] A1.4 `GET /health` returns 200 `{"status":"ok"}` within 60 s of start and makes no provider call (§3.2).
- [ ] A1.5 Limits: 2 vCPU, 3 GiB, up to 50 concurrent requests, 5 s per request (10 s for `/_test/reset`, export, import) (§2, §10).
- [ ] A1.6 Every provider request goes through `web_router` (package `webrouter>=0.12.0`), in-process or from a Python helper inside the container. No other route to a provider (§2). Nimble alone must be enough; Tavily is optional (§2).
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
- [ ] A4.4 Passwords stored with bcrypt/scrypt/Argon2 or equivalent. No plaintext, including in export (§6, §10).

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
- [ ] A6.6 Order of checks: auth (401) → JSON-object parse (400) → claimed-key lookup (409) → field validation (422).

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

## B. Ambiguities needing clarification (with a proposed default)

| # | Ambiguity (spec text) | Raised by | Proposed default if unanswered |
|---|---|---|---|
| B1 | Evidence is "every page that some search … returns, with its full text", yet lite/fast searches return only snippet or truncated body (§4 vs §9). Does a snippet count as evidence? Can snippets contain headers? | B+R | Treat any served text (snippet, body, extract) as citable text; cite only whole sentences. |
| B2 | "every build makes exactly one" successful domain search vs a build ending `failed` when no call succeeds; does a timed-out search count (§4, §8)? | B | Timed-out = not answered, so retry; a build that never gets one answered domain search ends per §8 `failed` only if nothing succeeded. |
| B3 | `spent_units` and `researched_at` in an export taken mid-build: do already-spent units of the running build count (§8 vs §10)? | B+R | Export pre-build values (spec text); in-flight spend dropped. |
| B4 | Wrong JSON type (e.g. `{"domain":5}`) with an already-claimed key: 409 or 400 (§7 vs §5)? | B | 400 for wrong type; 409 only after the body parses as an object and the type check is deferred to field validation. Confirm. |
| B5 | Refresh with malformed JSON or a JSON array body: ignored (202) or 400 (§7 "takes no body" vs "after the body has parsed")? | R | Ignore the body entirely. |
| B6 | Clock before the first reset: "follows the system time" vs "stands still between calls"; does `POST /_test/clock` before any reset freeze it? | B+R | Freeze from the first clock call. |
| B7 | Output offset: echo the fixture's offset or use UTC? | B | Use the offset of the last `now` set. |
| B8 | A partial-sentence substring of a page sentence can pass "single sentence"; must a citation be a whole page sentence (§4, A.1)? | B | Cite whole sentences within one line. |
| B9 | Several supported values: which one wins ("holds one of them")? | B | Most-cited, then first seen; deterministic. |
| B10 | A non-whole-dollar amount "is not a value": ignored, or does it block support under A.2 rule 5? | B | Treated as not a value (ignored). |
| B11 | Citation `url` after redirects: requested or final URL? | B | URL as served by the provider. |
| B12 | Auth details unspecified: email case-folding and trimming, whitespace-only `display_name`, max password length, fixture validation beyond duplicate email. | B+R | Case-insensitive unique email; reject whitespace-only name; cap password at a safe length. |
| B13 | Query-int edge cases such as `05`; precedence among 422 (key length) vs 400 (JSON) vs 404 (refresh of unknown dossier). | R | Accept `05` only if grader requires; check order per A6.6. |
| B14 | Appendix A gaps: `Inc.` merges adjacent sentences; `legal_name` cannot contain lowercase connectors or digits; `ceo` takes titles ("President Dana Ruiz") and drops names after capitalised lead-ins ("Since January Dana Ruiz …"); `2,014` as a year; `St.` splits. | R, B | Implement literally per the appendix; do not "fix" them. |
| B15 | The evidence is unbounded but the budget is 80 units: how large is the mock corpus per company? | B | Unknown; see C4. |

## C. Missing information (blocks implementation decisions)

### C1. WebRouter (`web_router`, `webrouter>=0.12.0`)
- [ ] Sync or async interface; function and class names for search, extract, and research (start, poll, collect).
- [ ] Parameters: `search_depth` values, result-count argument, how `render` is set or defaulted for nimble extract, how the provider and the `provider_config` are chosen.
- [ ] Error model: exceptions or status codes; how to tell "refused with an error status" (free) from "no answer" (charged) and from "answered with no page" (charged).
- [ ] Built-in retries, default timeouts and concurrency limits (they affect the 30 s / 120 s / 300 s rules and the exactly-one-domain-search rule).
- [ ] Whether it reports cost per call.
- [ ] Python and WebRouter versions pinned in the stage folder's dependency manifest (we have only the spec text).

### C2. Nimble response schemas
- [ ] Search result shape: fields for title, URL, snippet or body, and whether `fast` and `lite` bodies include header lines.
- [ ] Extract response shape and how a missing page is signalled.
- [ ] Research run: how to start, poll and collect; the output-schema format; the claim shape (value plus citation: URL and excerpt); whether the excerpt is verbatim.
- [ ] Live latency (searches over 10 s, research about 60 s per the spec).

### C3. Grader / mock environment
- [ ] Mock provider behaviour: does it inspect `render` or repeated domain-query searches; error and timeout injection; how "exactly one domain search" is counted.
- [ ] How the harness starts the image (`docker run -e PORT=…`, or via the `RUN.md` command); host architecture; build-time network/proxy limits.
- [ ] Fixture and corpus size per company.

### C4. Tavily
- [ ] Whether to use it at all (optional; costs 8 to 16 per search); behaviour when absent.

### Where to look
- A repository `anis123muhammad/dark-factory-dossier` has remote branches `docs/stage-1-nimble-webrouter-research`, `docs/stage-1-product-requirements`, `docs/stage-1-qa-plan`. At last fetch all pointed at the same commit as `main` (`5e9d153`), so they held no extra content. I did not open them further.
- WebRouter's own documentation is allowed by the spec (§intro). Reading it was NOT done here.

## D. Items both agents agree on (high confidence)
Literal Appendix A engine; atomic pre-dispatch budget reservation (timeouts still cost); one successful domain search per build; idempotency check order and raw-casing rule; epoch fencing so late provider results are dropped after reset/import; verbatim prose citations only, never `Facts:`; re-validate research claims; open questions on mid-build export and pre-reset clock.

## E. Items raised by only one agent (to confirm)
- Builder only: B1 evidence vs budget scale, B2, B8, B9, B10, B11, ID collisions with fixture ids (`u_1`), password-hash cost under the 5 s limit.
- Reviewer only: WebRouter-only enforcement and dual timeout profiles, B5, B14 details, leading zeros in query ints, an acceptance-check list.
