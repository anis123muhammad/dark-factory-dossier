# Stage 1 QA, Docker and Reliability Verification Plan

**Project:** Dossier, company research service (Dark Factory Hackathon 2026)
**Repository:** [anis123muhammad/dark-factory-dossier](https://github.com/anis123muhammad/dark-factory-dossier)
**Issue:** [#2](https://github.com/anis123muhammad/dark-factory-dossier/issues/2) Stage 1 QA, Docker and Reliability Verification Plan
**Deliverable path:** `docs/stage-1/qa-verification-plan.md`
**Owner:** Larry D. Ross, GitHub login `ldr-Fulcrum` (Issue #2 assignee)
**Plan branch:** `cursor/stage-1-qa-verification-plan-b54a` (based on `main` at `a418ebd`)
**Assigned lane branch named by Issue #2 and the assignments document:** `docs/stage-1-qa-plan`
**Prepared:** 2026-12-19
**Execution status:** No Docker build, container start, API call, mock-web run, or harness run has been executed for this plan. Every check below is **NOT RUN**.

This file is a verification plan. It does not implement the API, and it does not add or change a `Dockerfile`, `RUN.md`, or application source.

## Status rules

Use only these labels in this document:

| Label | Meaning |
|---|---|
| `NOT RUN` | A check that has not been executed. No pass or fail is allowed. |
| `OBSERVED` | A fact read from a named commit, issue, or public document. It is not a service test result. |
| `NEEDS VALIDATION` | A point that must be confirmed before anyone changes a check status, records a save, or opens a pull request. |

A later edit may change a row from `NOT RUN` only when the same edit attaches execution evidence: the commit tested, the command, the UTC time, and the output or log path. Author-run evidence stays labelled author-run until someone other than the author reruns it. A green run of the shipped sample tests is not, by itself, a Stage 1 pass. The participant guide states that Dossier Stage 1 ships 57% of its checks and that a green run on the shipped checks is not evidence of a stage.

Do not put secret values in this file, in logs pasted here, or in git.

## Position

| Item | What is supported | Status |
|---|---|---|
| Person | Larry D. Ross | Stated by the owner for this plan. The assignments document and `README.md` spell the surname Rose. |
| GitHub login | `ldr-Fulcrum` | `OBSERVED`. Issue #2 assignee. Public profile `name` field is `null` (queried 2026-12-19). |
| GitHub profile | https://github.com/ldr-Fulcrum | `OBSERVED` as the account URL. No separate BAND profile link was found. |
| Lane | Issue #2, this plan, branch name `docs/stage-1-qa-plan` in the issue and the assignments document | `OBSERVED` |
| BAND username | Not in Issue #2, the assignments document, or this repository | `NEEDS VALIDATION` |
| BAND Desktop installed and signed in | Not shown by the repository, the issue, or the assignments document | `NEEDS VALIDATION` |
| Human membership in the BAND room | Not shown. `README.md` says three agent seats verified room access. That sentence does not name Larry. | `NEEDS VALIDATION` |

The candidate introduction to Muhammad is corrected in the last section. It must not be sent with the unverified BAND sentences still in it.

## Sources read for this plan

| Source | What was read | Status |
|---|---|---|
| Official Stage 1 spec | https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md (raw file, 680 lines) | `OBSERVED` |
| Participant guide | https://github.com/band-ai/sf-buildathon-2026/blob/main/docs/participant-guide.md | `OBSERVED` |
| Mock web readme | https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/web/README.md | `OBSERVED` |
| Issue #2 | Body, labels `testing` and `reliability`, assignee `ldr-Fulcrum`, no comments | `OBSERVED` |
| Issues #1 and #3 | Titles, assignees, deliverable paths, and the provider split (Nimble required, Tavily optional, both through WebRouter) | `OBSERVED` |
| Assignments document | Team task PDF/DOCX supplied with this review. Task 2 is Larry D. Rose, login `ldr-Fulcrum`, Issue #2, branch `docs/stage-1-qa-plan`. | `OBSERVED` |
| Candidate markdown draft | The 2026-12-19 candidate plan supplied with this review | `OBSERVED` |
| This repository | `main`, `docs/stage-1-qa-plan`, `docs/stage-1-product-requirements`, `docs/stage-1-nimble-webrouter-research`, `chore/align-agent-mandates` | `OBSERVED` |

Stage 1 behavior in the tables below is taken from `stage-1.md`. The participant guide and the mock web readme are used for how a container is started and how controlled provider responses are produced. They are not used to invent extra Stage 1 endpoints.

Out of scope for the expected results in this plan: Stage 2, 3, and 4 behavior, including batches, history, contested values, executives, investors, Kernel, and Browserbase. Those names appear in `challenges/dossier/vocabulary.json` and in later spec files. They are not Stage 1 requirements.

## Repository inspection

Inspection date: 2026-12-19. No service was started.

| Ref | Commit | Subject | What the tree contains |
|---|---|---|---|
| `origin/main` | `a418ebd` | Merge pull request #4 from `chore/align-agent-mandates` | `README.md` and three mandate files only |
| `origin/chore/align-agent-mandates` | `76ad0fa` | chore: align agent mandates with verified runtimes | Same files. This commit is on `main`. |
| `origin/docs/stage-1-qa-plan` | `5e9d153` | updated current project section | Same four files. No plan document yet. |
| `origin/docs/stage-1-product-requirements` | `5e9d153` | same commit as the QA branch | `docs/stage-1/product-requirements.md` is absent |
| `origin/docs/stage-1-nimble-webrouter-research` | `5e9d153` | same commit as the QA branch | `docs/stage-1/nimble-webrouter-research.md` is absent |

`main` is two commits ahead of `docs/stage-1-qa-plan`. Those commits are `76ad0fa` and `a418ebd`. This plan branch starts at `a418ebd` so the notes below match the latest tree. `docs/stage-1-qa-plan` does not contain them.

`76ad0fa` changes only mandates:

- `mandates/Dossier Builder.md`: model id from `` `opus` `` to `` `claude-opus-5-5` ``, plus a note that the id came from that agent's system prompt and was not independently exposed by the CLI.
- `mandates/Factory Coordinator.md`: harness from GitHub Copilot to Claude Code, model from `` `__jam_provider_default__` `` to `` `claude-sonnet-5-5` ``, with the same kind of note.
- `mandates/Independent Reviewer.md`: unchanged at Antigravity ACP, model `` `gemini-4-hydrogen` ``, handle `akanaskhalid5/independent-reviewer`.

The commit message says the runtimes were verified. The mandate text says the model ids were not independently exposed by the CLI. Those two statements are not the same. See the validation list before anyone records the mandates as verified.

Files not present on `main` at `a418ebd` before this document:

- `Dockerfile`
- `RUN.md`
- `docker-compose.yml`
- application source
- `docs/stage-1/` (this file creates that directory)
- `FACTORY.md`, `room.json`, `stage-1/` through `stage-4/`, `dossier-runway.com.json`

The participant guide describes the graded tree as a separate result repository whose `stage-1/` folder holds that stage's `Dockerfile`, `RUN.md`, and source. Issue #2 asks for this plan inside `anis123muhammad/dark-factory-dossier` at `docs/stage-1/qa-verification-plan.md`. Both statements are about different files. This plan lives here. The service it will later check does not exist in this repository yet. Where that service will be built still needs confirmation (validation list).

`README.md` on `main` still lists "Larry D. Rose". It also gives DengYan He a UI role, describes research as Nimble through WebRouter without the optional Tavily provider, and summarizes later stages in wording that does not match the stage specs. Stage 1 of the official spec is an HTTP API only. The participant guide says the screens arrive in Stage 2. This plan does not edit `README.md`.

## What was wrong in the candidate draft

The candidate draft is not the plan of record. These items are corrected here:

| Candidate draft | Problem | What this plan uses |
|---|---|---|
| Spec path "TBD, confirm with Muhammad" | Issue #2 already links the official spec | The `stage-1.md` URL above |
| API section is one company lookup with six fields | Issue #2 and `stage-1.md` §6 through §10 require signup, login, create, get, refresh, list, health, reset, clock, export, and import | Those endpoints, with the status codes and error codes from the spec |
| "Nimble vs WebRouter" as two providers that fail over to each other | WebRouter is the required Python package `webrouter` (module `web_router`). The providers are `nimble` (mandatory) and `tavily` (optional). | `stage-1.md` §2 and §9 |
| Mock mode switched by an application environment variable, off by default | The spec does not define that switch | Point `NIMBLE_BASE_URL` and `TAVILY_BASE_URL` at the local mock web |
| Container restart must not corrupt state | §2 says disk is ephemeral and state need not survive a restart | Health must return after restart. State loss on restart is allowed. |
| Missing env var must crash at startup | Not a `stage-1.md` requirement | Recorded as unspecified, not as a pass condition |
| Ambiguous company name needs disambiguation | A company is a normalised domain, not a name search | Domain normalisation and `422 validation_failed` |
| Conflicting values must stay visible and must not be merged | §4 says the field holds one supported value and cites only excerpts that support that value. Keeping every candidate is Stage 2. | The Stage 1 rule |
| Deadline "Dec 21, 11:00am CT" | Not in `stage-1.md`, Issue #2, the assignments document, or the participant-guide text reviewed. `README.md` says the event dates are December 14-21, 2026. | Not used as a fact |
| Six fields as prose labels only | The API field names are fixed | `legal_name`, `hq_city`, `ceo`, `founded_year`, `headcount_range`, `funding_total` |
| Owner note is correct that the surname is Ross | The draft's endpoint and provider model is not | Name kept as Ross. Technical content replaced. |

The assignments document (Task 2) matches Issue #2's role, login, issue number, and branch name. It spells the surname Rose. It does not list the endpoint inventory that Issue #2 lists. This plan follows Issue #2 plus `stage-1.md` for the checks, and Ross for the name.

## Shared request rules

From `stage-1.md` §3.5 and §5. Apply these on every case below. All of them are `NOT RUN`.

- Request and response bodies are `application/json; charset=utf-8` where a body exists.
- Timestamps are RFC 3339 with an explicit offset.
- Unknown body fields are ignored. Unknown query parameters are ignored.
- IDs are opaque strings of at most 64 characters.
- Every 4xx and 5xx body is `{ "error": { "code": "<code>", "message": "<any wording>" } }`. The code is fixed. The message wording is not.
- The service must not produce 5xx, including under concurrent load and when a provider answers with an error.
- Protected routes without a valid bearer token are `401 unauthenticated`, including when a required `Idempotency-Key` is also missing. `401` is checked before the missing-key error.
- `GET /health`, `POST /_test/reset`, `POST /_test/clock`, `GET /_test/export`, and `POST /_test/import` do not require authentication.
- A wrong JSON type, or a body that does not parse, is `400 malformed_request`.
- A missing required field, or a value of the right type that breaks a stated rule, is `422 validation_failed`, unless a section gives a more specific code.
- Integer query parameters must be plain decimal digits. `1e9`, `4.0`, and `+4` are `422 validation_failed`.
- `Idempotency-Key` length is 1 to 255 characters, otherwise `422 validation_failed`. An absent or empty required key is `400 missing_idempotency_key` when the caller is authenticated.
- `limit` is an integer from 1 to 200. `offset` is an integer 0 or greater.

Domain normalisation, applied to every domain in a body or a path: trim surrounding whitespace, lowercase, remove one trailing `.`, remove one leading `www.`. The result must be a host name of two or more labels separated by `.`, each label 1 to 63 characters of `a-z`, `0-9`, and `-`, not starting or ending with `-`, total length at most 253. Anything else, including a URL with a scheme or a path, is `422 validation_failed`. Responses always carry the normalised domain.

`Acme-Robotics.TEST.`, `www.acme-robotics.test`, and `acme-robotics.test` are the same dossier. For idempotency they are still different requests, because the path or body bytes differ.

The six fields and their value types:

| Field | Value when `status` is `known` |
|---|---|
| `legal_name` | String, no surrounding whitespace |
| `hq_city` | String, city only, no region or country |
| `ceo` | String, full name |
| `founded_year` | Integer year |
| `headcount_range` | One of `1-10`, `11-50`, `51-200`, `201-500`, `501-1000`, `1001-5000`, `5001-10000`, `10001+` |
| `funding_total` | Integer, whole US dollars |

Each field object is `{ "value", "status", "citations" }`. `status` is `known` when `value` is not null, and `unknown` when `value` is null. A known field has one or more citations. An unknown field has `"citations": []`. A citation is `{ "url", "excerpt", "provider" }` with `provider` equal to `nimble` or `tavily`.

Support rules are Appendix A of `stage-1.md`, not a reviewer's paraphrase. An excerpt is copied from provider-served prose, 1 to 500 characters, with runs of whitespace collapsible to one space. It is not taken from header lines. A `Facts:` header is not a citation source. A field is `unknown` when no served excerpt supports a value, even if a research answer claims one. When more than one value is supported, the field holds one of them and cites only excerpts that support that chosen value.

## 1. Docker verification

The service under test is not in this repository yet. Do not mark any row passed because this plan was committed. Do not add a `Dockerfile` as part of Issue #2.

Expected delivery, from `stage-1.md` §2 and §3.1 and from the participant guide gate 3:

- A `Dockerfile` and a `RUN.md` whose command builds and starts the service with no manual setup.
- The image runs on its own with `-e PORT=<port>` and a port mapping. Compose is optional and is not how the service is started. The harness does not read Compose.
- The process listens on `0.0.0.0` using `PORT`, default `8080`.
- Runtime dependencies, initialization, and any seed data are inside that one image. The image install includes `webrouter[search,extract,research]>=0.12.0` from PyPI when the service uses the specified install.
- Provider calls go through `web_router` only, in process or through a Python helper inside the same container.
- Judge limits, when isolation is used: 2 vCPU, 3 GiB, first healthy response within 60 seconds, up to 50 requests in flight, per-request timeout 5 seconds (10 seconds for `POST /_test/reset`), outbound network at run time only to the provider endpoints the spec lists. Disk is ephemeral.
- Outbound network is available during `docker build`.

The participant guide's live example maps port 8000 with `-e PORT=8000`. That checks a non-default port. The spec default remains 8080 when `PORT` is unset.

| ID | Check | Expected, from the spec or the participant guide | Result |
|---|---|---|---|
| D-01 | `Dockerfile` exists in the stage folder that will be judged | File present. Not present in this repo at `a418ebd`. | `NOT RUN` |
| D-02 | `RUN.md` exists and is sufficient | A reader can build and start the container with the command in `RUN.md` and no extra manual steps. File absent here. | `NOT RUN` |
| D-03 | Clean image build | `docker build` from a clean context of the tested commit finishes without error. Record the commit and the image id. | `NOT RUN` |
| D-04 | Second build | The same commit builds and starts again. Do not require identical image digests unless `RUN.md` promises pinning. | `NOT RUN` |
| D-05 | Start with `PORT` set to a value other than 8080 | Process listens on that port. Example shape from the participant guide: `-e PORT=8000` and `-p 8000:8000`. | `NOT RUN` |
| D-06 | Bind address | Listens on `0.0.0.0`, not only on `127.0.0.1`. A successful connection to the published host port is not enough by itself. Read the bind address inside the container. | `NOT RUN` |
| D-07 | Default port | With `PORT` unset, the process listens on 8080. | `NOT RUN` |
| D-08 | `GET /health` | `200` and body `{"status":"ok"}` within 60 seconds of start. No provider call. Non-200 is allowed before ready. | `NOT RUN` |
| D-09 | Dependencies inside the image | A clean machine with only Docker can run the image. `webrouter` and provider SDK pieces required by §2 are installed at build time, not on the host at run time. | `NOT RUN` |
| D-10 | Compose is not required | The service starts without `docker compose`. A compose file may exist. The harness will not use it. | `NOT RUN` |
| D-11 | No secrets in the image or the repo | Image layers and `RUN.md` do not contain API keys or a filled `.env`. Names of variables may appear. | `NOT RUN` |
| D-12 | Restart | After the container is killed and started again, `/health` returns 200 within 60 seconds. Persisted dossiers are not required. | `NOT RUN` |
| D-13 | Isolated limits | When a harness isolated run exists to execute: 2 vCPU, 3 GiB, no outbound internet, provider calls only to the mock. Host mode is not the judging mode. | `NOT RUN` |
| D-14 | Empty `NIMBLE_BASE_URL` | The mock web readme says an empty value is set, so calls fail and the build ends `failed`. Unset is what falls back to `https://sdk.nimbleway.com`. This row's source is the mock web readme, not a sentence in `stage-1.md` §2. Do not score it until the validation list item is accepted. | `NOT RUN` |

Startup crash when `NIMBLE_API_KEY` is missing is not a required result. Do not add that expectation.

## 2. API test cases

Preconditions for dossier and list cases, unless a row says otherwise: `POST /_test/reset` with a fixture that includes `now` and at least the two sample users from §4, then `POST /auth/login` for one of them. The fixture passwords in the spec are the string `correct horse`. Seeded users must be able to log in immediately, and `user_id` must be the fixture `id`.

`POST /dossiers` and `POST /dossiers/{domain}/refresh` require `Idempotency-Key`. Refresh has no body. Any body sent to refresh is ignored for the replay comparison.

Builds are background work. `POST /dossiers` returns `202` while `state` is `building`. The 5 second per-request timeout is the HTTP timeout, not a deadline for the build to finish. Build timing is in the reliability section.

### 2.1 Health

| ID | Request | Expected | Result |
|---|---|---|---|
| H-01 | `GET /health` with no auth, service ready | `200` `{"status":"ok"}` | `NOT RUN` |
| H-02 | `GET /health` during startup, if a not-ready window is observable | Non-200 allowed until ready. Ready by 60 seconds. | `NOT RUN` |
| H-03 | Call log or mock log around `GET /health` | No provider call | `NOT RUN` |

### 2.2 Signup and login

`POST /auth/signup` body: `email`, `password`, `display_name`.
Success: `201` `{ "user_id", "display_name", "token" }`.

`POST /auth/login` body: `email`, `password`.
Success: `200` `{ "user_id", "display_name", "token" }`.

| ID | Case | Expected | Result |
|---|---|---|---|
| AU-01 | Signup with a new valid email, password of at least 8 characters, display name 1 to 100 characters | `201` and the three success fields | `NOT RUN` |
| AU-02 | Login with that email and password | `200`, same `user_id` and `display_name` | `NOT RUN` |
| AU-03 | Login as a fixture user | `200`, `user_id` equals the fixture `id` | `NOT RUN` |
| AU-04 | Signup with an email that already exists | `409 email_taken` | `NOT RUN` |
| AU-05 | Password shorter than 8 characters | `422 validation_failed` | `NOT RUN` |
| AU-06 | Password of exactly 8 characters, other fields valid | `201` | `NOT RUN` |
| AU-07 | Email not of the form `local@domain` | `422 validation_failed` | `NOT RUN` |
| AU-08 | Empty `display_name` | `422 validation_failed` | `NOT RUN` |
| AU-09 | `display_name` of 100 characters | `201` | `NOT RUN` |
| AU-10 | `display_name` of 101 characters | `422 validation_failed` | `NOT RUN` |
| AU-11 | Signup or login field missing | `422 validation_failed` | `NOT RUN` |
| AU-12 | Signup or login field of the wrong JSON type | `400 malformed_request` | `NOT RUN` |
| AU-13 | Body is not JSON | `400 malformed_request` | `NOT RUN` |
| AU-14 | Unknown extra field on an otherwise valid signup | Ignored. Same success as without it. | `NOT RUN` |
| AU-15 | Login with a wrong password | `401 unauthenticated` | `NOT RUN` |
| AU-16 | Login with an unknown email | `401 unauthenticated` | `NOT RUN` |
| AU-17 | Two signups or logins for one account | Both tokens work. Tokens do not expire. Spec does not define a logout endpoint. | `NOT RUN` |
| AU-18 | Stored password | Not plaintext. bcrypt, scrypt, Argon2, or an equivalent is acceptable. Inspect an export without committing it. | `NOT RUN` |

### 2.3 Dossier creation

`POST /dossiers` with `Authorization: Bearer <token>`, `Idempotency-Key`, and `{ "domain": "<domain>" }`.

| ID | Case | Expected | Result |
|---|---|---|---|
| C-01 | New normalised domain | `202` `{ "dossier_id", "domain", "state": "building" }`. Domain in the body is normalised. | `NOT RUN` |
| C-02 | Same domain again after the dossier exists, new idempotency key | `200` with that `dossier_id`, normalised `domain`, and current `state`. No new build. | `NOT RUN` |
| C-03 | `www.acme-robotics.test` and `acme-robotics.test` | One dossier | `NOT RUN` |
| C-04 | `domain` missing | `422 validation_failed` | `NOT RUN` |
| C-05 | Domain that is a URL with a scheme or a path | `422 validation_failed` | `NOT RUN` |
| C-06 | Domain that fails the host rules (empty label, leading hyphen, single label, too long) | `422 validation_failed` | `NOT RUN` |
| C-07 | `domain` not a string | `400 malformed_request` | `NOT RUN` |
| C-08 | No bearer token | `401 unauthenticated` even if the idempotency key is also missing | `NOT RUN` |
| C-09 | Malformed or unknown bearer token | `401 unauthenticated` | `NOT RUN` |
| C-10 | Authenticated, idempotency key absent or empty | `400 missing_idempotency_key` | `NOT RUN` |
| C-11 | Key longer than 255 characters | `422 validation_failed` | `NOT RUN` |
| C-12 | First use of a key | The normal `202` or `200` from C-01 or C-02 | `NOT RUN` |
| C-13 | Replay: same user, method, path, and JSON body | `200`, JSON body identical to the original response. No new build and no provider call. | `NOT RUN` |
| C-14 | Same key, different body | `409 idempotency_key_reuse` | `NOT RUN` |
| C-15 | Same key and same body except unknown fields | Treated as the same body, so it is a replay (`200`) | `NOT RUN` |
| C-16 | Same key, different path | Not a replay. The other path succeeds on its own rules. | `NOT RUN` |
| C-17 | Key reused after the original request failed with 4xx | Treated as a first use | `NOT RUN` |
| C-18 | After a successful create, same key with a body that would now be invalid | `409 idempotency_key_reuse`, because an already claimed key is resolved before field validation | `NOT RUN` |
| C-19 | Two users use the same key string | No interaction between them | `NOT RUN` |
| C-20 | Whitespace and key order differ, JSON value matches | Replay | `NOT RUN` |
| C-21 | Concurrent identical requests with an unused key | Exactly one normal response. The others are `200` with that same body. The create happens once. | `NOT RUN` |
| C-22 | Concurrent requests for the same domain with different keys | One dossier and one build | `NOT RUN` |

### 2.4 Dossier retrieval

`GET /dossiers/{domain}` with a bearer token.

| ID | Case | Expected | Result |
|---|---|---|---|
| G-01 | Domain with no dossier | `404 not_found` | `NOT RUN` |
| G-02 | Path domain needs normalisation | Lookup uses the normalised domain. Response `domain` is normalised. | `NOT RUN` |
| G-03 | While the first build runs | `state` is `building`. All six fields are `unknown` with null values and empty citations. `researched_at` is null. | `NOT RUN` |
| G-04 | After a build completes `ready` | `state` is `ready`. `researched_at` is the build time from the service clock. `fields` has all six names. `spent_units` is the sum of provider-call costs so far. | `NOT RUN` |
| G-05 | Known and unknown fields | Known: non-null value, one or more citations. Unknown: null value, empty citations. | `NOT RUN` |
| G-06 | A later build is running | `state` is `building`. `fields` stay at the last `ready` build. | `NOT RUN` |
| G-07 | Latest build `failed`, and an earlier build was `ready` | `state` is `failed`. Fields stay as that earlier ready build left them. | `NOT RUN` |
| G-08 | Latest build `failed`, and no build has ever completed `ready` | `state` is `failed`. Every field is `unknown`. | `NOT RUN` |
| G-09 | No auth | `401 unauthenticated` | `NOT RUN` |
| G-10 | Mock call log during GET | No provider call | `NOT RUN` |
| G-11 | Citation check against served text | Each excerpt supports its value under Appendix A and was served for that URL by the named provider. No invented or reworded citation. | `NOT RUN` |

### 2.5 Dossier refresh

`POST /dossiers/{domain}/refresh` with bearer token and `Idempotency-Key`. No body.

| ID | Case | Expected | Result |
|---|---|---|---|
| RF-01 | Dossier exists, no build running | `202` `{ "dossier_id", "domain", "state": "building" }`. The build makes provider calls even if nothing changed. | `NOT RUN` |
| RF-02 | Refresh while a build is running | `202` with the same body shape. No second build. | `NOT RUN` |
| RF-03 | No dossier | `404 not_found` | `NOT RUN` |
| RF-04 | No auth | `401 unauthenticated` | `NOT RUN` |
| RF-05 | Authenticated, key missing | `400 missing_idempotency_key` | `NOT RUN` |
| RF-06 | Replay of the same key | `200` with the original JSON body. No extra build and no provider call. | `NOT RUN` |
| RF-07 | A body is sent | Ignored for replay detection and for behavior | `NOT RUN` |
| RF-08 | After the refresh build reaches `ready` | `spent_units` includes the new build's costs. `researched_at` is the new build's time. | `NOT RUN` |

### 2.6 Dossier listing

`GET /dossiers` with a bearer token.

| ID | Case | Expected | Result |
|---|---|---|---|
| L-01 | No query | `200` `{ "dossiers", "has_more" }`. Default `limit` 50, default `offset` 0. Ordered by domain ascending. | `NOT RUN` |
| L-02 | Each item | `dossier_id`, `domain`, `state`, `legal_name` (value or null), `researched_at`, `spent_units` | `NOT RUN` |
| L-03 | `q` matches domain or legal name, case insensitive | Only those dossiers | `NOT RUN` |
| L-04 | `q` empty | Every dossier | `NOT RUN` |
| L-05 | `limit` and `offset` inside range | Page of that size. `has_more` is true when more items exist. | `NOT RUN` |
| L-06 | `limit` 0, 201, or non-decimal (`1e9`, `4.0`, `+4`) | `422 validation_failed` | `NOT RUN` |
| L-07 | Negative `offset` | `422 validation_failed` | `NOT RUN` |
| L-08 | Unknown query parameter | Ignored | `NOT RUN` |
| L-09 | No auth | `401 unauthenticated` | `NOT RUN` |
| L-10 | Mock call log | No provider call | `NOT RUN` |

### 2.7 Reset and clock

| ID | Case | Expected | Result |
|---|---|---|---|
| RS-01 | `POST /_test/reset` with a valid fixture, no auth | `204`. Later reads see only that fixture: seeded users only, no dossiers, no stored idempotent responses. | `NOT RUN` |
| RS-02 | Seeded login after reset | Login works. `user_id` is the fixture id. | `NOT RUN` |
| RS-03 | Second reset with a different fixture | Previous users, dossiers, and idempotency records are gone. | `NOT RUN` |
| RS-04 | Reset while a build is running | That build must not write state after the reset. | `NOT RUN` |
| RS-05 | Fixture `now` | Clock becomes that timestamp. | `NOT RUN` |
| RS-06 | Two users with the same email | `422 validation_failed`. State unchanged. | `NOT RUN` |
| RS-07 | Reset timeout window | The spec allows 10 seconds for this request. | `NOT RUN` |
| CK-01 | `POST /_test/clock` with a later RFC 3339 `now` and an explicit offset, no auth | `204` | `NOT RUN` |
| CK-02 | Two reads with no clock call between them | The same timestamp | `NOT RUN` |
| CK-03 | `now` earlier than the current clock | `422 validation_failed`. Clock unchanged. | `NOT RUN` |
| CK-04 | `now` missing offset, or wrong JSON type | Wrong type is `400 malformed_request`. A string that breaks the timestamp rule is `422 validation_failed`. | `NOT RUN` |
| CK-05 | Before the first reset | Clock follows system time. After reset, only reset and `POST /_test/clock` move it. | `NOT RUN` |

### 2.8 Export and import

Treat export bodies as private. They may contain session tokens. Do not commit them.

| ID | Case | Expected | Result |
|---|---|---|---|
| EX-01 | `GET /_test/export`, no auth | `200` JSON with `track` equal to `dossier`, `format_version` equal to `1`, and a `state` object | `NOT RUN` |
| EX-02 | `POST /_test/import` of that object into a service that has other data | `204`. Destination state matches the export. Accounts, password hashes, bearer tokens, dossier ids, states, fields, citations, `researched_at`, `spent_units`, and stored idempotent responses are preserved. Identities and timestamps are not regenerated. | `NOT RUN` |
| EX-03 | Import repeated | Same state, no duplicates | `NOT RUN` |
| EX-04 | Login with an existing token after import | Token still works. Failed idempotency keys stay reusable. | `NOT RUN` |
| EX-05 | Import makes no provider call | Imported dossiers are not researched again | `NOT RUN` |
| EX-06 | Export taken while a build is running, then imported | Dossier is at its last completed build, or `failed` with every field `unknown` if none had completed | `NOT RUN` |
| EX-07 | Clock across export and import | Unchanged by either call | `NOT RUN` |
| EX-08 | Invalid JSON | `400 malformed_request` | `NOT RUN` |
| EX-09 | Missing fields, wrong `track`, wrong `format_version`, or invalid `state` | `422 validation_failed`. Destination unchanged. | `NOT RUN` |
| EX-10 | Reset after import | Imported state is cleared | `NOT RUN` |
| EX-11 | Timeout window | 10 seconds, same as the spec's control-call timeout | `NOT RUN` |
| EX-12 | Plaintext password in `state` | Not present. Login with the original password still works after import. | `NOT RUN` |

## 3. Reliability

These cases use the mock web in section 4 unless a row says the live host. None have been run.

Provider cost, per `stage-1.md` §9, charged to the build that made the call:

| Call | Units |
|---|---|
| Nimble search `lite` / `fast` / `deep` | 1 / 5 / 15 |
| Tavily search `lite` / `fast` / `deep` | 8 / 16 / 16 |
| Nimble extract, per URL requested, including a URL with no page | 1 |
| Tavily extract, per URL requested, including a URL with no page | 2 |
| Nimble research, when the run is started. Polls and collection cost 0 | 25 |

A provider error status costs 0. A timeout or a dropped connection costs the table amount. A search returns at most 10 results. A Nimble extract does not set `render`. Each build stops before its own spending would exceed 80 units. `spent_units` on the dossier is the total since creation, so it can be more than 80 after more than one build. A call the provider refuses with an error does not count as a search that "answers" for the one-exact-domain-search rule.

| ID | Scenario | Expected | Result |
|---|---|---|---|
| R-01 | Invalid domains | Covered by C-05 and C-06. No dossier is created. | `NOT RUN` |
| R-02 | Authentication failures | Covered by AU-15, AU-16, C-08, C-09. No dossier mutation. | `NOT RUN` |
| R-03 | Duplicate create | C-02. One dossier. | `NOT RUN` |
| R-04 | Concurrent creates and idempotent replays | C-21 and C-22. Also §11: concurrent requests match some serial order. Up to 50 in flight is the stated load. The service still does not return 5xx. | `NOT RUN` |
| R-05 | Provider HTTP error on every call in a build | Build ends `failed`. Fields unchanged. Those calls cost 0. The service stays up for the next request. | `NOT RUN` |
| R-06 | Provider timeout or connection failure | The build does not hang past the §8 bounds below. The timed-out call still costs its units. | `NOT RUN` |
| R-07 | One provider method returns 429 | Spec requires a non-5xx service response. It does not require a specific retry count. Record what the service does. Cost of a 429 is 0. Confirm there is no unbounded retry storm using the mock call log. | `NOT RUN` |
| R-08 | Malformed provider payload | Build does not take the process down. A field is asserted only with a supporting citation. If nothing usable was served, the field stays `unknown` or the build `failed` under the "none of its provider calls succeeded" rule. Record which of those the implementation does, against a log. | `NOT RUN` |
| R-09 | Tavily base URL unset or Tavily returning errors, Nimble answering | Research still completes. Tavily is optional. | `NOT RUN` |
| R-10 | Nimble returning errors, Tavily answering, if Tavily is enabled | Nimble-only research must still be possible in a separate run. This row checks that a failed Nimble does not by itself get papered over in a way that violates "every service must be able to research using Nimble alone." A build with no successful provider call ends `failed`. | `NOT RUN` |
| R-11 | Company with no supporting prose | Fields are `unknown`, citations `[]`, and the build can still be `ready`. Values are not invented. | `NOT RUN` |
| R-12 | Research answer claims a value its citation does not support | That claim is not asserted. Field follows Appendix A only. | `NOT RUN` |
| R-13 | Excerpt from a header line, or a `Facts:` JSON value, offered as if it were a citation | Not a valid citation. Prose rules in Appendix A decide support. | `NOT RUN` |
| R-14 | Excerpt that is not one sentence, is empty, is over 500 characters, or is reworded | Does not support the value | `NOT RUN` |
| R-15 | Negating phrase from Appendix A.3 (`in talks to`, `plans to`, `not`, `former`, and the rest of that list) | Excerpt supports nothing | `NOT RUN` |
| R-16 | Two supported values for one field | Field holds one of them. Every citation on that field supports that one value. | `NOT RUN` |
| R-17 | Headcount stated as a number inside a §4 range | Value is that range. Example in the spec: about 120 people supports `51-200`. | `NOT RUN` |
| R-18 | Funding stated as `$12M` or `12 million dollars` | `funding_total` 12000000 when the rest of Appendix A holds. Amounts that are not whole dollars are not a value. Other currencies are not amounts. | `NOT RUN` |
| R-19 | Per-build budget | The build stops before its own new spend would exceed 80. `spent_units` matches the call log. A second build may raise the lifetime total above 80. | `NOT RUN` |
| R-20 | Exactly one successful search whose query is the normalised domain | Other successful searches use other queries. Errored searches do not count. | `NOT RUN` |
| R-21 | Fast providers | If every provider call in the build answers within one second, the build ends within 10 seconds of the request. | `NOT RUN` |
| R-22 | Live Nimble timing bounds | Only when `NIMBLE_BASE_URL` is unset or its host is `sdk.nimbleway.com`. The build does not give up on a call that has waited less than 30 seconds, does not stop gathering because of elapsed time during the first 120 seconds, and still ends `ready` or `failed` within 300 seconds. Do not run this against the live host as part of a routine mock pass. | `NOT RUN` |
| R-23 | Idempotency under a failed first attempt and under concurrency | C-17 and C-21, plus a replay after the dossier has changed: the stored original body is returned and no provider call is made. | `NOT RUN` |
| R-24 | Reads during provider trouble | `GET /health`, `GET /dossiers/{domain}`, and `GET /dossiers` make no provider call. | `NOT RUN` |

R-08 is intentionally not a guessed status code. `stage-1.md` does not publish a separate error code for a malformed provider body. The hard requirements are: no 5xx, no unsupported assertion, and `failed` when none of the provider calls succeeded.

## 4. Mock provider

Scored checks run against a local mock web, not against live Nimble. The participant guide says that directly. Live `runway.com` capture spends Nimble credit and is a submission artifact for the highest completed stage. It is not a Stage 1 QA pass and is not part of this run.

There is no Stage 1 requirement for an application `MOCK_MODE` flag. Do not add one in order to satisfy this plan.

Controlled responses, from `challenges/dossier/web/README.md`:

1. Build and start the mock web from the challenge package. It listens on port 8080 and reads a corpus from `/data/corpus`.
2. Start the service on the same Docker network with `PORT` set and with:
   - `NIMBLE_API_KEY` any non-empty string
   - `NIMBLE_BASE_URL=http://web:8080/nimble`
   - `TAVILY_API_KEY` any non-empty string when Tavily is under test
   - `TAVILY_BASE_URL=http://web:8080/tavily` when Tavily is under test
3. Leave `NIMBLE_BASE_URL` unset, or set it to the real host, only for an explicit live run. Never set it to an empty string.
4. The mock does not check key values. It does not use the internet or a model. The same request against the same corpus and epoch returns the same answer.
5. The sample corpus is `challenges/dossier/web/corpus/sample`. Companies are fictional `.test` domains.

Admin routes need `X-Mock-Admin: <MOCK_ADMIN_TOKEN>`. Without that token they answer 404. `GET /_mock/health` needs no token and returns `{"status":"ok"}` after the corpus loads.

Use these controls to drive reliability cases. They were not called for this plan.

| Mock control | Use |
|---|---|
| `POST /_mock/reset` with `{"epoch": 0}` | Clear the call log and faults. |
| `GET /_mock/log` | Assert provider, method, depth, query, URLs, cost, and status. This is the evidence for budget, "no provider call", and retry behavior. |
| `POST /_mock/faults` mode `error` | Provider method returns 500. Cost 0. Use for R-05. |
| `POST /_mock/faults` mode `rate_limit` | Provider method returns 429. Cost 0. Use for R-07. |
| `POST /_mock/faults` mode `delay` with `seconds` from just above 0 through 10 | Slow answer at normal cost. The mock readme caps this delay at 10 seconds, so it cannot by itself produce the 30 second live-Nimble wait in R-22. |
| `POST /_mock/weather` | Probabilistic 429 from the corpus `traits.json` rate limit. The sample traits are not the graded corpus. |

Stage 1 provider routes the service must be able to reach through WebRouter:

- Nimble: `POST /v2/search`, `POST /v2/extract`, and the agent-run routes `nimble-python` uses to start, poll, and fetch a research run.
- Tavily, if enabled: `POST /search` and `POST /extract`. Tavily has no research route.

Kernel and Browserbase prefixes exist on the same mock image for later stages. Stage 1 does not require them. `stage-1.md` §2 does not list `KERNEL_*` or `BROWSERBASE_*`.

The official harness (`python -m harness run --track dossier`) is the eventual execution tool for shipped checks. Running it is `NOT RUN`. A pass there still leaves the spec rows in this file to be checked, because the shipped suite is partial.

`challenges/dossier/test/conftest.py` was read. It documents a 60 second health wait and a harness restart that SIGKILLs the container and waits for `/health`. The Stage 1 test modules `test_auth.py`, `test_dossiers.py`, and `test_sample.py` were listed and were not used as the source of the expected results above.

## 5. Independent review checklist

Compare the implementation, when it exists, to each row. Do not check a row off from a teammate summary. Result stays `NOT RUN` until evidence is attached.

| ID | Spec | Requirement | Result |
|---|---|---|---|
| IR-01 | §1 | Caller identifies a company by web domain. The service keeps one dossier of the six fields, built in the background, readable many times, refreshable. HTTP API only. | `NOT RUN` |
| IR-02 | §1 | Every asserted value cites at least one excerpt that a provider endpoint served to this service, and that excerpt supports the value. No invented, reworded, or mismatched citation. | `NOT RUN` |
| IR-03 | §1, §9 | No single build spends more than 80 units. | `NOT RUN` |
| IR-04 | §1 | Contact data, people search, and fields other than the six are absent from Stage 1 responses. | `NOT RUN` |
| IR-05 | §2 | `Dockerfile` and `RUN.md` build and start the service with no manual setup. One container holds runtime dependencies. Compose is not required to start. | `NOT RUN` |
| IR-06 | §2 | Provider access only through `web_router`, package `webrouter>=0.12.0` with the search, extract, and research extras. No direct provider HTTP from the service. | `NOT RUN` |
| IR-07 | §2 | Nimble alone is enough. Tavily is optional. Missing Tavily does not block research while Nimble answers. Live judging supplies a Nimble key only. | `NOT RUN` |
| IR-08 | §2 | Environment names used at run time match the table: `PORT`, `NIMBLE_API_KEY`, `NIMBLE_BASE_URL`, `TAVILY_API_KEY`, `TAVILY_BASE_URL`. Tavily's base URL is passed in `provider_config` when Tavily is used. | `NOT RUN` |
| IR-09 | §2, §3.1, §3.2 | Listen on `0.0.0.0` and `PORT` (default 8080). Health within 60 seconds. Limits in §2 hold under an isolated run. | `NOT RUN` |
| IR-10 | §3.2 | `/health` returns `200 {"status":"ok"}` and makes no provider call. | `NOT RUN` |
| IR-11 | §3.3 | Reset is unauthenticated, returns 204, replaces all state, supports repeats, and a build that was in flight does not write after the reset. | `NOT RUN` |
| IR-12 | §3.4 | Clock moves only by reset and `POST /_test/clock` after the first reset. It stands still between calls. An earlier `now` is `422` and changes nothing. | `NOT RUN` |
| IR-13 | §3.5, §5 | JSON, timestamps, unknown fields, id length, and the error status/code table, including no 5xx. | `NOT RUN` |
| IR-14 | §4 | Domain normalisation and rejection of non-hosts. | `NOT RUN` |
| IR-15 | §4 | Six field names, types, headcount enum, citation shape, known/unknown rules. | `NOT RUN` |
| IR-16 | §4, Appendix A | Evidence, the one exact-domain search, prose excerpts, and the support rules including negations and normalisation. | `NOT RUN` |
| IR-17 | §4 | Fixture users can log in. Duplicate fixture emails are `422` and change nothing. | `NOT RUN` |
| IR-18 | §6 | Signup and login responses and error codes. Hashed passwords. Tokens do not expire. Multiple sessions work. Email verification, password reset, refresh tokens, and role endpoints are absent. | `NOT RUN` |
| IR-19 | §6 | Every route except health, `/_test/*`, signup, and login requires a bearer token. | `NOT RUN` |
| IR-20 | §7 | Idempotency for create and refresh, including replay status `200`, cross-user isolation, concurrency, and key reuse after 4xx. | `NOT RUN` |
| IR-21 | §8 | Create, get, refresh, and list behavior, states `building` / `ready` / `failed`, and the rule that reads do not call providers. | `NOT RUN` |
| IR-22 | §8 | Build time bounds for fast providers and for live Nimble. | `NOT RUN` |
| IR-23 | §9 | Unit costs, including timeout cost and zero cost on error status. Extract of a missing page still costs. Research polls cost 0. | `NOT RUN` |
| IR-24 | §10 | Export and import round trip, rejection cases, no provider call on import, clock unchanged, private handling of tokens. | `NOT RUN` |
| IR-25 | §11 | Concurrent requests match some serial order, including at the stated load. | `NOT RUN` |
| IR-26 | Guide gate 3 | `stage-1/` builds and serves from a clean container by following `RUN.md`. | `NOT RUN` |
| IR-27 | Guide | Host-mode success is not accepted as the final Docker result. Isolated mode is the judging mode. | `NOT RUN` |

## 6. Items that need validation before any status change

Do not change a `NOT RUN` row, do not mark this plan saved as verified, and do not open a pull request until the owner has reviewed this list. Opening the pull request is also withheld because that was the instruction for this revision. Issue #2 still says a pull request is the later submission step.

1. BAND username or handle. It is not in the assignments document, Issue #2, or the repo. The draft intro left it as a placeholder. Supply the exact handle before any intro is sent.
2. BAND profile link. Not found. Use "not available" until Larry supplies one.
3. "BAND Desktop is installed and I'm signed in." Unverified. Do not send it as a fact.
4. Human room access. The README's room sentence is about three agent seats, not about Larry. Do not claim the room add is done.
5. Surname spelling in team materials. Use Larry D. Ross, login `ldr-Fulcrum`. The assignments document and `README.md` say Rose. GitHub `name` is null, so the profile page does not confirm the spelling. Muhammad has to correct the README and the assignments document. This plan does not mark that correction done.
6. Pull request base. `docs/stage-1-qa-plan` is at `5e9d153`. `main` is at `a418ebd`. This branch starts from `main`. Confirm the base before a PR exists. No PR is open.
7. Where the service under test will live. This repo has no `stage-1/` service tree. The participant guide puts `Dockerfile` and `RUN.md` in the result repository's `stage-1/` folder. Confirm that path before D-01 is executed.
8. Task 1 and Task 3 documents. `docs/stage-1/product-requirements.md` and `docs/stage-1/nimble-webrouter-research.md` are not on their branches. Do not treat them as inputs. When they appear, reconcile them to `stage-1.md` and do not let them override it.
9. Mandate runtime claims. `76ad0fa` is titled as verified runtimes, and the files say the model ids were not independently exposed by the CLI. Factory Coordinator's harness value changed from GitHub Copilot to Claude Code. Confirm against Band Desktop before anyone saves those mandates as verified.
10. README drift listed in the repository section (Rose, UI role, Nimble-only wording, later-stage summaries). Out of this file's edit scope. Not corrected.
11. Clock time "Dec 21, 11:00am CT" from the candidate draft. Not found in the sources reviewed. Do not schedule or cite it until the submission channel states it.
12. `KERNEL_*` and `BROWSERBASE_*` in the participant guide's live `docker run` example. Not in `stage-1.md` §2. Do not require them for Stage 1 until the spec or Muhammad says so.
13. Empty `NIMBLE_BASE_URL` (row D-14). Source is the mock web readme. Accept or drop it as a Stage 1 gate before scoring.
14. No required fail-fast when a provider key is missing at process start. Do not score a crash, or the lack of a crash, as a defect until a written contract says which one is required.
15. Restart may drop state. Do not fail D-12 for an empty data store after restart.
16. Conflicting supported values: Stage 1 keeps one supported value. Do not import the Stage 2 "keep every candidate" rule into these cases.
17. No ambiguous-name endpoint. Do not add the candidate draft's disambiguation case.
18. No in-app mock switch. Mocking is the base URL pair pointed at the mock web.
19. Shipped tests are partial. `test_auth.py`, `test_dossiers.py`, and `test_sample.py` were not mined for extra assertions. A later green harness run does not close IR-01 through IR-27.
20. Dependency manifest filename. The spec says the stage folder's manifest lists `webrouter>=0.12.0`. It does not name `requirements.txt` versus another file. Check the file the service actually ships. Do not invent one now.
21. Password hash. Any of bcrypt, scrypt, Argon2, or an equivalent passes. Do not require one library. The plaintext check is `NOT RUN`.
22. Idempotency replay of a `202` is `200` with the same JSON body. Reviewers must use that rule.
23. The 5 second timeout is the HTTP request timeout. Builds continue after `202`. Do not fail a build for still running after the POST returns.
24. Budget is per build (80). `spent_units` is cumulative. Do not fail a dossier whose lifetime total exceeds 80 after a second build that itself stayed within 80.
25. R-08 has no invented status code. Record the observed behavior against the log before anyone marks it pass or fail.
26. R-22 and any live `runway.com` capture hit the real Nimble host and can spend credit. Do not run them under this plan without a separate approval. They have not been run.
27. Export bodies can contain tokens. None have been taken. Do not commit one.
28. Every D, H, AU, C, G, RF, L, RS, CK, EX, R, and IR row in this file is `NOT RUN`. Repository notes marked `OBSERVED` are file and document inspection only.

## 7. How to record a run later

When a check is actually executed, add a row to a run log. Do not delete the `NOT RUN` history. Replace the result only in the same change that adds the evidence.

| Field | Required content |
|---|---|
| Check id | For example `D-08` |
| Commit | Full git commit of the service under test, and the commit of this plan |
| Command | The exact command, without secret values |
| Time | UTC timestamp |
| Result | `pass`, `fail`, or `not run`, plus `author-run` or `independent` |
| Evidence | Log path or pasted output with secrets removed |
| Mock or live | `mock web`, `unset base URL`, or `live` |

No run log rows exist yet.

## 8. Introduction to Muhammad, corrected and not sent

The candidate text was the following. The two long dashes in the original are written here as `--` so this file does not contain that character:

```text
Hello Muhammad -- Larry D. Ross here (small correction from the assignments PDF: Ross, not Rose). 1. BAND username/handle: [your exact handle] 2. Profile link: [link, or 'not available'] 3. BAND Desktop is installed and I'm signed in. Add me to the room and I'll confirm access. My lane is Issue #2 -- QA, Docker & Reliability plan on docs/stage-1-qa-plan.
```

What is consistent with the materials:

- The surname in the assignments document is Rose, and the correction to Ross matches the owner name for this plan.
- The GitHub login `ldr-Fulcrum` matches the Issue #2 assignee.
- The lane is Issue #2, and the branch name in that issue and in the assignments document is `docs/stage-1-qa-plan`.

What conflicts or is unsupported:

- The BAND handle is still a placeholder. Sending the brackets would publish an incomplete identity.
- "Profile link" was not in the document. The only confirmed URL is https://github.com/ldr-Fulcrum, and that profile has no public name.
- "BAND Desktop is installed and I'm signed in" was not verified from the repo, the issue, or the assignments document.
- "Add me to the room" is not done. The README claim covers agent seats, not this account.
- The candidate plan behind that intro does not match `stage-1.md` (see the correction table). The message should not say the candidate draft is the verification plan.
- Issue #2 asks for a pull request. This revision does not open one.

Text that matches the evidence, if Larry wants to send it after he fills the two blanks himself:

```text
Hello Muhammad, Larry D. Ross here (GitHub: ldr-Fulcrum). The assignments document spells the surname Rose. The spelling to use is Ross.

1. BAND username/handle: <Larry fills this from BAND. It is not in the repo or the assignments document.>
2. Profile link: not available in the materials reviewed. GitHub profile: https://github.com/ldr-Fulcrum
3. BAND Desktop install, sign-in, and room access are not verified yet. I will confirm them before anyone records them. The README note about room access refers to the three agent seats, not to this account.

My lane is Issue #2, the Stage 1 QA, Docker and Reliability plan. The issue and the assignments document name the branch docs/stage-1-qa-plan. The plan file is docs/stage-1/qa-verification-plan.md. No check in it has been run. I have not opened a pull request.
```

Do not send the paragraph above until items 1 and 3 in the validation list are filled with values Larry has actually checked.
