# Stage 1 QA, Docker and Reliability Verification Plan

**Project:** Dossier, company research service (Dark Factory Hackathon 2026)
**Repository:** [anis123muhammad/dark-factory-dossier](https://github.com/anis123muhammad/dark-factory-dossier)
**Issue:** [#2](https://github.com/anis123muhammad/dark-factory-dossier/issues/2)
**Branch:** `docs/stage-1-qa-plan`
**Deliverable:** `docs/stage-1/qa-verification-plan.md`
**Owner:** Larry D. Ross (`ldr-Fulcrum`, BAND `@ldr`)
**Specification:** [Dossier Stage 1](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md)
**Prepared:** 2026-12-19
**Execution status:** No Docker build, container start, API call, mock-web run, or harness run has been executed. Every check in this plan is **NOT RUN**.

This document defines how Stage 1 will be verified. It does not implement the API, and it does not add or change a `Dockerfile`, `RUN.md`, or application source.

The Dossier Builder delivers `Dockerfile`, `RUN.md`, and the Stage 1 service during implementation. QA owns the verification requirements in this file and will run them once those files exist.

## 1. What this plan covers

| Confirmed item | Section |
|---|---|
| Docker build verification | §3 and commands T-D |
| `Dockerfile` and `RUN.md` verification requirements | §2 and commands T-D |
| API testing | §4 and commands T-A |
| Error handling | §5 and commands T-E |
| Reliability | §6 and commands T-R |
| Persistence, including ephemeral disk and export/import | §7 and commands T-P |
| Concrete test commands and expected results | §9 |

Official behavior is `stage-1.md`. Container startup and the local mock web follow the [participant guide](https://github.com/band-ai/sf-buildathon-2026/blob/main/docs/participant-guide.md) and the [mock web readme](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/web/README.md). Stage 2, 3, and 4 endpoints are out of scope. Those include batches, history, contested values, executives, investors, Kernel, and Browserbase.

A row moves off `NOT RUN` only when the same change records the service commit, the command, the UTC time, and the output, with secrets removed. Author-run evidence stays labelled author-run until someone else reruns it. The participant guide states that the shipped Dossier Stage 1 checks are 57% of the suite, and that a green run of those shipped checks is not evidence of a stage.

## 2. Dockerfile and RUN.md requirements

These files are not in this repository. The Dossier Builder adds them with the Stage 1 implementation. The checks below are the acceptance requirements for those files. Their result stays `NOT RUN` until the files exist and the commands in §9 have been run.

`stage-1.md` §2 and the participant guide gate 3 require:

- A `Dockerfile` in the stage folder that `docker build` can build with no manual setup.
- A `RUN.md` whose command builds and starts that image with no manual setup.
- The image runs on its own with `-e PORT=<port>` and a port mapping. `docker-compose.yml` is optional. Compose is not how the service is started, and the harness does not read it.
- The process listens on `0.0.0.0` using `PORT`. The default port is `8080` when `PORT` is unset.
- Runtime dependencies, initialization, and any seed data are inside that single image. The image install includes `webrouter[search,extract,research]>=0.12.0` from PyPI.
- Every provider call goes through `web_router` (package `webrouter`), in process or through a Python helper inside the same container.
- Judge limits for an isolated run: 2 vCPU, 3 GiB, first healthy response within 60 seconds, up to 50 requests in flight, per-request timeout 5 seconds (10 seconds for `POST /_test/reset` and for export/import), outbound network at run time only to the provider endpoints the spec lists.
- Outbound network is available during `docker build`.
- The image and `RUN.md` contain no API keys and no filled `.env`. Variable names may appear.

| ID | Requirement | Expected | Result |
|---|---|---|---|
| DR-01 | `Dockerfile` is present in the Builder's stage folder | `docker build` accepts that directory | `NOT RUN` |
| DR-02 | `RUN.md` is present and sufficient | Following only `RUN.md` on a clean machine builds and starts the service | `NOT RUN` |
| DR-03 | Single container | Health succeeds without Compose and without host-installed language runtimes | `NOT RUN` |
| DR-04 | `webrouter` inside the image | `webrouter[search,extract,research]>=0.12.0` is installed at image build | `NOT RUN` |
| DR-05 | No secrets in the image or `RUN.md` | No key material in layers or in the run instructions | `NOT RUN` |

## 3. Docker build verification

Run these after DR-01 and DR-02 can see the Builder's files. Record the service commit with every result.

| ID | Check | Expected | Result |
|---|---|---|---|
| D-01 | Clean `docker build` | Build finishes without error. Record the image id. | `NOT RUN` |
| D-02 | Second build of the same commit | The image builds and starts again. Identical image digests are required only if `RUN.md` promises pinning. | `NOT RUN` |
| D-03 | `PORT` set to a value other than 8080 | The process listens on that port. Command shape: `-e PORT=8000` and `-p 8000:8000`. | `NOT RUN` |
| D-04 | Bind address | The process listens on `0.0.0.0`. A connection to the published host port is required and is not sufficient. Read the bind address inside the container. | `NOT RUN` |
| D-05 | Default port | With `PORT` unset, the process listens on 8080. | `NOT RUN` |
| D-06 | `GET /health` | `200` and `{"status":"ok"}` within 60 seconds of start. No provider call. A non-200 response is allowed before the service is ready. | `NOT RUN` |
| D-07 | Isolated limits | 2 vCPU, 3 GiB, no outbound internet, provider calls only to the mock. Host mode is not the judging mode. | `NOT RUN` |
| D-08 | Restart | After the container is killed and started again, `/health` returns 200 within 60 seconds. See §7: dossiers do not have to still be there. | `NOT RUN` |
| D-09 | Empty `NIMBLE_BASE_URL` | The mock web readme: an empty value is set, calls fail, and the build ends `failed`. Unset falls back to `https://sdk.nimbleway.com`. | `NOT RUN` |

`stage-1.md` does not require the process to crash at startup when a provider key is missing. Do not score a crash, or the lack of a crash, as a Docker defect.

## 4. API testing

Shared rules from `stage-1.md` §3.5, §4, and §5 apply to every case. All cases are `NOT RUN`.

- Bodies are `application/json; charset=utf-8` where a body exists.
- Timestamps are RFC 3339 with an explicit offset.
- Unknown body fields and unknown query parameters are ignored.
- IDs are opaque strings of at most 64 characters.
- Every 4xx and 5xx body is `{ "error": { "code": "<code>", "message": "<any wording>" } }`. The code is fixed. The message wording is not.
- The service must not produce 5xx, including under concurrent load and when a provider answers with an error.
- Protected routes without a valid bearer token are `401 unauthenticated`, including when a required `Idempotency-Key` is also missing.
- `GET /health`, `POST /_test/reset`, `POST /_test/clock`, `GET /_test/export`, and `POST /_test/import` do not require authentication.
- A body that does not parse, or a field of the wrong JSON type, is `400 malformed_request`.
- A missing required field, or a value of the right type that breaks a stated rule, is `422 validation_failed`, unless a section gives a more specific code.
- Integer query parameters are plain decimal digits. `1e9`, `4.0`, and `+4` are `422 validation_failed`.
- `Idempotency-Key` length is 1 to 255 characters, otherwise `422 validation_failed`. An absent or empty required key on an authenticated call is `400 missing_idempotency_key`.
- `limit` is an integer from 1 to 200. `offset` is an integer of 0 or greater.

Domain normalisation, for every domain in a body or path: trim, lowercase, remove one trailing `.`, remove one leading `www.`. The result is a host name of two or more labels separated by `.`, each label 1 to 63 characters of `a-z`, `0-9`, and `-`, not starting or ending with `-`, total length at most 253. Anything else, including a URL with a scheme or a path, is `422 validation_failed`. Responses carry the normalised domain.

`Acme-Robotics.TEST.`, `www.acme-robotics.test`, and `acme-robotics.test` are the same dossier. For idempotency they are different requests, because the path or body differs.

| Field | Value when `status` is `known` |
|---|---|
| `legal_name` | String, no surrounding whitespace |
| `hq_city` | String, city only |
| `ceo` | String, full name |
| `founded_year` | Integer year |
| `headcount_range` | One of `1-10`, `11-50`, `51-200`, `201-500`, `501-1000`, `1001-5000`, `5001-10000`, `10001+` |
| `funding_total` | Integer, whole US dollars |

Each field object is `{ "value", "status", "citations" }`. `status` is `known` when `value` is not null, and `unknown` when `value` is null. A known field has one or more citations. An unknown field has `"citations": []`. A citation is `{ "url", "excerpt", "provider" }` with `provider` equal to `nimble` or `tavily`.

Support is Appendix A of `stage-1.md`. An excerpt is copied from provider-served prose, 1 to 500 characters, with runs of whitespace collapsible to one space. Header lines, including `Facts:`, are not citations. A field is `unknown` when no served excerpt supports a value. When more than one value is supported, the field holds one of them and cites only excerpts that support that value.

Preconditions for dossier cases, unless a row says otherwise: `POST /_test/reset` with a fixture that includes `now` and users who can log in, then `POST /auth/login`. The sample fixture in §4 uses password `correct horse`. A seeded user's `user_id` is that user's `id` in the fixture.

`POST /dossiers` and `POST /dossiers/{domain}/refresh` require `Idempotency-Key`. Refresh has no body. Any body on refresh is ignored for replay comparison.

Builds run in the background. `POST /dossiers` returns `202` while `state` is `building`. The 5 second per-request timeout is the HTTP timeout. It is not a deadline for the build to finish.

### 4.1 Health

| ID | Request | Expected | Result |
|---|---|---|---|
| H-01 | `GET /health` with no auth, service ready | `200` `{"status":"ok"}` | `NOT RUN` |
| H-02 | `GET /health` during startup, if a not-ready window is observable | Non-200 is allowed until ready. Ready by 60 seconds. | `NOT RUN` |
| H-03 | Mock call log around `GET /health` | No provider call | `NOT RUN` |

### 4.2 Signup and login

`POST /auth/signup` with `email`, `password`, `display_name` returns `201` `{ "user_id", "display_name", "token" }`.

`POST /auth/login` with `email` and `password` returns `200` `{ "user_id", "display_name", "token" }`.

| ID | Case | Expected | Result |
|---|---|---|---|
| AU-01 | New email, password of at least 8 characters, display name 1 to 100 characters | `201` and the three success fields | `NOT RUN` |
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
| AU-17 | Two logins for one account | Both tokens work. Tokens do not expire. | `NOT RUN` |
| AU-18 | Stored password | A password hash (bcrypt, scrypt, Argon2, or an equivalent). Plaintext is not acceptable. Inspect an export and do not commit it. | `NOT RUN` |

### 4.3 Dossier creation

`POST /dossiers` with `Authorization: Bearer <token>`, `Idempotency-Key`, and `{ "domain": "<domain>" }`.

| ID | Case | Expected | Result |
|---|---|---|---|
| C-01 | New normalised domain | `202` `{ "dossier_id", "domain", "state": "building" }` | `NOT RUN` |
| C-02 | Same domain after the dossier exists, new idempotency key | `200` with that `dossier_id`, normalised `domain`, and current `state`. No new build. | `NOT RUN` |
| C-03 | `www.acme-robotics.test` and `acme-robotics.test` | One dossier | `NOT RUN` |
| C-04 | `domain` missing | `422 validation_failed` | `NOT RUN` |
| C-05 | Domain is a URL with a scheme or a path | `422 validation_failed` | `NOT RUN` |
| C-06 | Domain fails the host rules | `422 validation_failed` | `NOT RUN` |
| C-07 | `domain` is not a string | `400 malformed_request` | `NOT RUN` |
| C-08 | No bearer token | `401 unauthenticated`, including when the idempotency key is also missing | `NOT RUN` |
| C-09 | Malformed or unknown bearer token | `401 unauthenticated` | `NOT RUN` |
| C-10 | Authenticated, idempotency key absent or empty | `400 missing_idempotency_key` | `NOT RUN` |
| C-11 | Key longer than 255 characters | `422 validation_failed` | `NOT RUN` |
| C-12 | First use of a key | The normal `202` or `200` from C-01 or C-02 | `NOT RUN` |
| C-13 | Replay: same user, method, path, and JSON body | `200`, JSON body identical to the original response. No new build and no provider call. | `NOT RUN` |
| C-14 | Same key, different body | `409 idempotency_key_reuse` | `NOT RUN` |
| C-15 | Same key, body differs only by unknown fields | Replay (`200`) | `NOT RUN` |
| C-16 | Same key, different path | Not a replay. The other path follows its own rules. | `NOT RUN` |
| C-17 | Key reused after the original request failed with 4xx | Treated as a first use | `NOT RUN` |
| C-18 | After a successful create, same key with a body that fails field validation | `409 idempotency_key_reuse` | `NOT RUN` |
| C-19 | Two users use the same key string | No interaction between them | `NOT RUN` |
| C-20 | Same JSON value, different whitespace or key order | Replay | `NOT RUN` |
| C-21 | Concurrent identical requests with an unused key | One normal response. The others are `200` with that same body. The create happens once. | `NOT RUN` |
| C-22 | Concurrent requests for the same domain with different keys | One dossier and one build | `NOT RUN` |

### 4.4 Dossier retrieval

`GET /dossiers/{domain}` with a bearer token.

| ID | Case | Expected | Result |
|---|---|---|---|
| G-01 | No dossier for the domain | `404 not_found` | `NOT RUN` |
| G-02 | Path domain needs normalisation | Lookup uses the normalised domain. Response `domain` is normalised. | `NOT RUN` |
| G-03 | First build still running | `state` is `building`. All six fields are `unknown`. `researched_at` is null. | `NOT RUN` |
| G-04 | Build completed `ready` | `state` is `ready`. All six fields are present. `researched_at` is the build time from the service clock. `spent_units` is the provider cost so far. | `NOT RUN` |
| G-05 | Known and unknown fields | Known: non-null value and one or more citations. Unknown: null value and empty citations. | `NOT RUN` |
| G-06 | A later build is running | `state` is `building`. `fields` stay at the last `ready` build. | `NOT RUN` |
| G-07 | Latest build `failed` after an earlier `ready` build | `state` is `failed`. Fields stay as that earlier ready build left them. | `NOT RUN` |
| G-08 | `failed` and no build has completed `ready` | `state` is `failed`. Every field is `unknown`. | `NOT RUN` |
| G-09 | No auth | `401 unauthenticated` | `NOT RUN` |
| G-10 | Mock call log during GET | No provider call | `NOT RUN` |
| G-11 | Citations | Each excerpt supports its value under Appendix A and was served for that URL by the named provider. | `NOT RUN` |

### 4.5 Dossier refresh

`POST /dossiers/{domain}/refresh` with a bearer token and `Idempotency-Key`. No body.

| ID | Case | Expected | Result |
|---|---|---|---|
| RF-01 | Dossier exists, no build running | `202` `{ "dossier_id", "domain", "state": "building" }`. The build calls providers even if nothing changed. | `NOT RUN` |
| RF-02 | Refresh while a build is running | `202`. No second build. | `NOT RUN` |
| RF-03 | No dossier | `404 not_found` | `NOT RUN` |
| RF-04 | No auth | `401 unauthenticated` | `NOT RUN` |
| RF-05 | Authenticated, key missing | `400 missing_idempotency_key` | `NOT RUN` |
| RF-06 | Replay of the same key | `200` with the original JSON body. No extra build and no provider call. | `NOT RUN` |
| RF-07 | A body is sent | Ignored | `NOT RUN` |
| RF-08 | Refresh build reaches `ready` | `spent_units` includes the new build. `researched_at` is the new build time. | `NOT RUN` |

### 4.6 Dossier listing

`GET /dossiers` with a bearer token.

| ID | Case | Expected | Result |
|---|---|---|---|
| L-01 | No query | `200` `{ "dossiers", "has_more" }`. Default `limit` 50, default `offset` 0. Ordered by domain ascending. | `NOT RUN` |
| L-02 | Each item | `dossier_id`, `domain`, `state`, `legal_name` (value or null), `researched_at`, `spent_units` | `NOT RUN` |
| L-03 | `q` matches domain or legal name, case insensitive | Only those dossiers | `NOT RUN` |
| L-04 | `q` empty | Every dossier | `NOT RUN` |
| L-05 | `limit` and `offset` inside range | That page. `has_more` is true when more items exist. | `NOT RUN` |
| L-06 | `limit` 0, 201, or a non-decimal (`1e9`, `4.0`, `+4`) | `422 validation_failed` | `NOT RUN` |
| L-07 | Negative `offset` | `422 validation_failed` | `NOT RUN` |
| L-08 | Unknown query parameter | Ignored | `NOT RUN` |
| L-09 | No auth | `401 unauthenticated` | `NOT RUN` |
| L-10 | Mock call log | No provider call | `NOT RUN` |

### 4.7 Reset and clock

| ID | Case | Expected | Result |
|---|---|---|---|
| RS-01 | `POST /_test/reset` with a valid fixture, no auth | `204`. Later reads see only that fixture: seeded users, no dossiers, no stored idempotent responses. | `NOT RUN` |
| RS-02 | Login after reset | Login works. `user_id` is the fixture id. | `NOT RUN` |
| RS-03 | Second reset with a different fixture | Previous users, dossiers, and idempotency records are gone. | `NOT RUN` |
| RS-04 | Reset while a build is running | That build does not write state after the reset. | `NOT RUN` |
| RS-05 | Fixture `now` | The clock becomes that timestamp. | `NOT RUN` |
| RS-06 | Two users with the same email | `422 validation_failed`. State unchanged. | `NOT RUN` |
| RS-07 | Reset duration | The request finishes within the 10 second control timeout. | `NOT RUN` |
| CK-01 | `POST /_test/clock` with a later RFC 3339 `now` and an explicit offset, no auth | `204` | `NOT RUN` |
| CK-02 | Two reads with no clock call between them | The same timestamp | `NOT RUN` |
| CK-03 | `now` earlier than the current clock | `422 validation_failed`. Clock unchanged. | `NOT RUN` |
| CK-04 | `now` has the wrong JSON type, or is a string that is not an offset timestamp | Wrong type: `400 malformed_request`. Invalid timestamp string: `422 validation_failed`. | `NOT RUN` |
| CK-05 | Before the first reset | The clock follows system time. After reset, only reset and `POST /_test/clock` move it. | `NOT RUN` |

## 5. Error handling

`stage-1.md` §5 is the error contract. Endpoint-specific codes are in §6, §7, §8, and §10. Every row is `NOT RUN`.

| Status | `code` | When | Covered by |
|---|---|---|---|
| 400 | `malformed_request` | Body does not parse, or a field has the wrong JSON type | AU-12, AU-13, C-07, CK-04, EX-08 |
| 400 | `missing_idempotency_key` | Authenticated create or refresh has no key or an empty key | C-10, RF-05 |
| 401 | `unauthenticated` | Missing, malformed, or unknown bearer token. Login with a wrong password or unknown email. | AU-15, AU-16, C-08, C-09, G-09, RF-04, L-09 |
| 404 | `not_found` | No dossier for the normalised domain | G-01, RF-03 |
| 409 | `email_taken` | Signup email already registered | AU-04 |
| 409 | `idempotency_key_reuse` | Same user and key, different body. Also a later invalid body for a key that already succeeded. | C-14, C-18 |
| 422 | `validation_failed` | Missing field, illegal domain, short password, bad display name, bad email form, bad key length, bad `limit` or `offset`, clock moved backward, duplicate fixture email, bad import | AU-05, AU-07, AU-08, AU-10, AU-11, C-04, C-05, C-06, C-11, L-06, L-07, RS-06, CK-03, EX-09 |

Additional rules:

- On a protected route, missing authentication wins over a missing idempotency key (`401`, not `400`).
- A replay of a successful create or refresh returns `200` with the original JSON body, including when the original status was `202`.
- The human-readable `message` may use any wording. Compare `code` and HTTP status.
- Provider failures, timeouts, and malformed provider payloads must not surface as a service `5xx`. See R-05 and R-08. `stage-1.md` does not define a separate client error code for a malformed provider body.

## 6. Reliability

Use the mock web in §8. None of these cases have been run.

Provider cost per `stage-1.md` §9, charged to the build that made the call:

| Call | Units |
|---|---|
| Nimble search `lite` / `fast` / `deep` | 1 / 5 / 15 |
| Tavily search `lite` / `fast` / `deep` | 8 / 16 / 16 |
| Nimble extract, per URL requested, including a URL with no page | 1 |
| Tavily extract, per URL requested, including a URL with no page | 2 |
| Nimble research, when the run is started. Polls and collection cost 0 | 25 |

A provider error status costs 0. A timeout or a dropped connection costs the table amount. A search returns at most 10 results. A Nimble extract does not set `render`. Each build stops before its own spending would exceed 80 units. `spent_units` on the dossier is the total since creation, so it can exceed 80 after a later build that itself stayed within 80. An errored search does not count toward the one exact-domain search rule.

| ID | Scenario | Expected | Result |
|---|---|---|---|
| R-01 | Invalid domains | C-05 and C-06. No dossier is created. | `NOT RUN` |
| R-02 | Authentication failures | AU-15, AU-16, C-08, C-09. No dossier mutation. | `NOT RUN` |
| R-03 | Duplicate create | C-02. One dossier. | `NOT RUN` |
| R-04 | Concurrent creates | C-21 and C-22. §11: concurrent requests match some serial order. Load up to 50 in flight. No 5xx. | `NOT RUN` |
| R-05 | Every provider call in a build returns an error status | Build ends `failed`. Fields unchanged. Those calls cost 0. The next request still works. | `NOT RUN` |
| R-06 | Provider timeout or connection failure | The build ends within the §8 bounds below. The timed-out call still costs its units. | `NOT RUN` |
| R-07 | Provider returns 429 | The service response is not 5xx. A 429 costs 0. The mock call log shows the retry count. The spec does not require a fixed retry number. | `NOT RUN` |
| R-08 | Malformed provider payload | The process stays up. No value is asserted without a supporting citation. Record whether the field stays `unknown` or the build ends `failed`. | `NOT RUN` |
| R-09 | Tavily unset or erroring, Nimble answering | Research still completes. Tavily is optional. | `NOT RUN` |
| R-10 | Nimble erroring | A separate run with Nimble alone still researches. A build whose provider calls all fail ends `failed`. | `NOT RUN` |
| R-11 | No supporting prose for the company | Fields are `unknown` with empty citations. The build may still be `ready`. | `NOT RUN` |
| R-12 | Research claim whose citation does not support the value | The claim is not asserted. Appendix A decides the field. | `NOT RUN` |
| R-13 | Excerpt taken from a header or from `Facts:` | Not a valid citation | `NOT RUN` |
| R-14 | Excerpt is not one sentence, is empty, is over 500 characters, or is reworded | Does not support the value | `NOT RUN` |
| R-15 | A negating phrase from Appendix A.3 | The excerpt supports nothing | `NOT RUN` |
| R-16 | Two supported values for one field | The field holds one of them. Every citation on that field supports that value. | `NOT RUN` |
| R-17 | Headcount stated as a number inside a §4 range | The value is that range. The spec example "about 120 people" supports `51-200`. | `NOT RUN` |
| R-18 | Funding stated as `$12M` or `12 million dollars` | `funding_total` is `12000000` when the rest of Appendix A holds. A non-whole dollar amount is not a value. Other currencies are not amounts. | `NOT RUN` |
| R-19 | Per-build budget | The build stops before its own new spend would exceed 80. `spent_units` matches the call log. | `NOT RUN` |
| R-20 | Successful searches | Exactly one successful search uses the normalised domain as its exact query. Other successful searches use other queries. | `NOT RUN` |
| R-21 | Fast providers | If every provider call answers within one second, the build ends within 10 seconds of the request. | `NOT RUN` |
| R-22 | Live Nimble timing | Only when `NIMBLE_BASE_URL` is unset or its host is `sdk.nimbleway.com`. The build waits at least 30 seconds on a slow call, keeps gathering through the first 120 seconds, and ends `ready` or `failed` within 300 seconds. This is not part of a routine mock run. | `NOT RUN` |
| R-23 | Idempotency after failure and after the dossier changes | C-17 and C-21. A replay after the dossier changes returns the stored body and makes no provider call. | `NOT RUN` |
| R-24 | Reads while providers are failing | `GET /health`, `GET /dossiers/{domain}`, and `GET /dossiers` make no provider call. | `NOT RUN` |

## 7. Persistence

`stage-1.md` draws a hard line between process memory, disk, and export/import. All of these checks are `NOT RUN`.

### Inside one running process

Until reset, import, or process exit, the service keeps accounts, password hashes, bearer tokens, dossiers (ids, states, fields, citations, `researched_at`, `spent_units`), idempotent request records, and the service clock after the first reset. A dossier created in this process is readable by any authenticated user until one of those events. Tokens do not expire during that lifetime.

### Ephemeral disk and restart

`stage-1.md` §2: disk is ephemeral, and state need not survive a container restart.

`stage-1.md` §10: state need not survive an abrupt container restart.

D-08 passes when `/health` returns `200` within 60 seconds after the container is killed and started again. Users, dossiers, tokens, and idempotency records may be gone. Their absence is allowed. Their presence is also allowed. Restart survival is not the persistence requirement.

`docker restart` keeps a container's writable layer. `docker rm` followed by a new `docker run` does not. Either outcome for stored dossiers is acceptable. Do not fail D-08 because state disappeared, and do not fail it because a writable layer still holds files.

### Export and import

`GET /_test/export` and `POST /_test/import` are the supported way to move state to another process. Both are unauthenticated. Export may contain session tokens. Do not commit an export.

| ID | Case | Expected | Result |
|---|---|---|---|
| EX-01 | `GET /_test/export` | `200` with `track` `dossier`, `format_version` `1`, and `state` | `NOT RUN` |
| EX-02 | `POST /_test/import` of that object onto a service that already has other data | `204`. Accounts, password hashes, bearer tokens, dossier ids, states, fields, citations, `researched_at`, `spent_units`, and completed idempotent responses match the export. Identities and timestamps are not regenerated. | `NOT RUN` |
| EX-03 | Import repeated | Same state, no duplicates | `NOT RUN` |
| EX-04 | Existing token after import | The token still works. Failed idempotency keys stay reusable. | `NOT RUN` |
| EX-05 | Provider log during import | No provider call. Imported dossiers are not researched again. | `NOT RUN` |
| EX-06 | Export taken while a build is running, then imported | The dossier is at its last completed build, or `failed` with every field `unknown` if none had completed | `NOT RUN` |
| EX-07 | Clock | Export and import do not change the clock | `NOT RUN` |
| EX-08 | Invalid JSON | `400 malformed_request` | `NOT RUN` |
| EX-09 | Missing fields, wrong `track`, wrong `format_version`, or invalid `state` | `422 validation_failed`. Destination unchanged. | `NOT RUN` |
| EX-10 | Reset after import | Imported state is cleared. Reset is replacement with the fixture, not a merge. | `NOT RUN` |
| EX-11 | Control timeout | Export and import finish within 10 seconds | `NOT RUN` |
| EX-12 | Password material | The export has no plaintext password. Login with the original password still works after import. | `NOT RUN` |

Import is replacement, not merge. It must accept an unchanged export from this same service. It must not depend on the source process, files, volume, port, or network address. Replacing state with a fresh fixture does not satisfy EX-02.

## 8. Mock provider

Scored checks run against the local mock web. Live Nimble is not the routine path. A live `runway.com` capture spends credit and is a submission artifact for the highest completed stage. It is outside this plan's routine run. R-22 is the only live timing case, and it has not been run.

Stage 1 does not define an application mock switch. Point the provider base URLs at the mock:

- `NIMBLE_API_KEY` any non-empty string, and `NIMBLE_BASE_URL=http://web:8080/nimble`
- `TAVILY_API_KEY` any non-empty string, and `TAVILY_BASE_URL=http://web:8080/tavily`, when Tavily is under test
- Never set `NIMBLE_BASE_URL` to an empty string

The mock listens on port 8080, reads a corpus from `/data/corpus`, and does not check key values. The sample corpus is `challenges/dossier/web/corpus/sample`. Admin routes need `X-Mock-Admin: <MOCK_ADMIN_TOKEN>`. `GET /_mock/health` needs no token and returns `{"status":"ok"}` after the corpus loads.

| Mock control | Use | Result |
|---|---|---|
| `POST /_mock/reset` `{"epoch": 0}` | Clear the call log and faults | `NOT RUN` |
| `GET /_mock/log` | Evidence for cost, retries, and "no provider call" | `NOT RUN` |
| `POST /_mock/faults` mode `error` | Method returns 500 at cost 0. Use for R-05. | `NOT RUN` |
| `POST /_mock/faults` mode `rate_limit` | Method returns 429 at cost 0. Use for R-07. | `NOT RUN` |
| `POST /_mock/faults` mode `delay` | Normal answer after at most 10 seconds. This delay cannot produce the 30 second live wait in R-22. | `NOT RUN` |

Nimble routes used through WebRouter: `POST /v2/search`, `POST /v2/extract`, and the research-run routes. Tavily, when enabled: `POST /search` and `POST /extract`. Tavily has no research route. Kernel and Browserbase are on the same mock image for later stages. `stage-1.md` §2 does not list them.

`python -m harness run --track dossier` is the shipped-check runner. Running it is `NOT RUN`. A pass there still leaves the rows in this file to be checked.

## 9. Test commands and expected results

Every command in this section is **NOT RUN**. Run them only after the Dossier Builder has delivered `Dockerfile` and `RUN.md`. Replace `$STAGE` with that stage directory. Run the mock commands from a checkout of `band-ai/sf-buildathon-2026`. The key value `local` is the non-secret sample from the mock web readme. Do not paste real provider keys into the shell history or into git.

### T-D. Docker, RUN.md, health, port

```sh
# T-D1. Follow RUN.md exactly on a clean machine.
# Expected: the image builds and the container starts with no extra manual steps.
# Result: NOT RUN

# T-D2. Explicit build, non-default PORT, mock providers.
docker network create dossier
docker build -t dossier-web challenges/dossier/web
docker run --rm -d --name web --network dossier \
  -e MOCK_ADMIN_TOKEN=local-admin \
  -v "$PWD/challenges/dossier/web/corpus/sample:/data/corpus:ro" \
  -p 8080:8080 dossier-web

docker build -t dossier-stage1 "$STAGE"
docker run --rm -d --name dossier-stage1 --network dossier \
  -e PORT=8000 -p 8000:8000 \
  -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble \
  -e TAVILY_API_KEY=local -e TAVILY_BASE_URL=http://web:8080/tavily \
  dossier-stage1

curl -sf http://127.0.0.1:8080/_mock/health
curl -sS -D - http://127.0.0.1:8000/health
```

Expected for T-D2: mock health is `200` `{"status":"ok"}`. Service health is `200` `{"status":"ok"}` within 60 seconds. Result: `NOT RUN`.

```sh
# T-D3. Default port. New container, PORT unset, publish 8080.
docker run --rm -d --name dossier-default --network dossier \
  -p 8080:8080 \
  -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble \
  -e TAVILY_API_KEY=local -e TAVILY_BASE_URL=http://web:8080/tavily \
  dossier-stage1
curl -sS -D - http://127.0.0.1:8080/health
```

Expected: `200` `{"status":"ok"}` on port 8080. Result: `NOT RUN`. Stop the port-8080 mock first, or map the service to a free host port, so the two publishes do not collide. The process inside the container still listens on 8080.

```sh
# T-D4. Bind address inside the container.
docker exec dossier-stage1 sh -c 'cat /proc/net/tcp /proc/net/tcp6'
```

Expected: a listen socket whose address is `0.0.0.0` (or the IPv6 any-address) on the configured `PORT`. A listen socket only on `127.0.0.1` fails D-04. If the image has no shell, record that the bind address could not be read and leave D-04 `NOT RUN`. Result: `NOT RUN`.

```sh
# T-D5. Second clean build of the same commit.
docker build --no-cache -t dossier-stage1-again "$STAGE"
```

Expected: build completes and a container from that tag passes T-D2 health. Result: `NOT RUN`.

### T-A. API

```sh
BASE=http://127.0.0.1:8000

# T-A1. Reset and seeded login. Expected: 204, then 200 with user_id u_ada.
curl -sS -D - -X POST $BASE/_test/reset -H 'Content-Type: application/json' \
  -d '{"now":"2026-03-01T09:00:00+00:00","users":[{"id":"u_ada","email":"ada@example.com","password":"correct horse","display_name":"Ada"},{"id":"u_bob","email":"bob@example.com","password":"correct horse","display_name":"Bob"}]}'
curl -sS -D - -X POST $BASE/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","password":"correct horse"}'

# T-A2. Signup. Expected: 201 with user_id, display_name, token.
curl -sS -D - -X POST $BASE/auth/signup -H 'Content-Type: application/json' \
  -d '{"email":"new@example.com","password":"correct horse","display_name":"Ada"}'

# T-A3. Create. Expected: 202, state building, domain acme-robotics.test.
TOKEN=<token from T-A1>
curl -sS -D - -X POST $BASE/dossiers \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: create-acme-1' \
  -d '{"domain":"www.Acme-Robotics.TEST."}'

# T-A4. Get and list. Expected: 200. While building, six unknown fields.
curl -sS -D - $BASE/dossiers/acme-robotics.test -H "Authorization: Bearer $TOKEN"
curl -sS -D - "$BASE/dossiers?limit=50&offset=0" -H "Authorization: Bearer $TOKEN"

# T-A5. Refresh. Expected: 202, state building.
curl -sS -D - -X POST $BASE/dossiers/acme-robotics.test/refresh \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Idempotency-Key: refresh-acme-1'

# T-A6. Replay of T-A3. Expected: 200 and the same JSON body as the original 202. No second build.
curl -sS -D - -X POST $BASE/dossiers \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: create-acme-1' \
  -d '{"domain":"www.Acme-Robotics.TEST."}'

# T-A7. Clock stands still. Expected: 204, then two dossier reads share researched_at once a build is ready.
curl -sS -D - -X POST $BASE/_test/clock -H 'Content-Type: application/json' \
  -d '{"now":"2026-03-01T10:00:00+00:00"}'
```

Result for T-A1 through T-A7: `NOT RUN`.

### T-E. Error handling

```sh
BASE=http://127.0.0.1:8000

# Expected 401 unauthenticated.
curl -sS -D - -X POST $BASE/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","password":"wrong-password"}'
curl -sS -D - -X POST $BASE/dossiers -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: no-auth' -d '{"domain":"acme-robotics.test"}'

# Expected 400 malformed_request.
curl -sS -D - -X POST $BASE/auth/signup -H 'Content-Type: application/json' -d 'not-json'

# Expected 422 validation_failed.
curl -sS -D - -X POST $BASE/auth/signup -H 'Content-Type: application/json' \
  -d '{"email":"not-an-email","password":"short","display_name":""}'

# Expected 409 email_taken after AU-01 or the fixture user exists.
curl -sS -D - -X POST $BASE/auth/signup -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","password":"correct horse","display_name":"Ada"}'

# Expected 400 missing_idempotency_key.
curl -sS -D - -X POST $BASE/dossiers \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"domain":"other-co.test"}'

# Expected 422 validation_failed.
curl -sS -D - -X POST $BASE/dossiers \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: bad-domain' \
  -d '{"domain":"https://acme-robotics.test/about"}'

# Expected 404 not_found.
curl -sS -D - $BASE/dossiers/missing-co.test -H "Authorization: Bearer $TOKEN"

# Expected 409 idempotency_key_reuse.
curl -sS -D - -X POST $BASE/dossiers \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: create-acme-1' \
  -d '{"domain":"other-co.test"}'
```

Result: `NOT RUN`. Compare HTTP status and `error.code`. Message wording may differ.

### T-P. Persistence

```sh
BASE=http://127.0.0.1:8000

# T-P1. Export while the container is still running.
# Expected: 200, track dossier, format_version 1, state present.
curl -sS $BASE/_test/export -o /tmp/dossier-export.json

# T-P2. Reset, then import. Expected: reset 204, import 204.
# The imported token from T-A1 still returns 200 for GET /dossiers/acme-robotics.test
# when that dossier had been exported. Identities are unchanged.
curl -sS -D - -X POST $BASE/_test/reset -H 'Content-Type: application/json' \
  -d '{"now":"2026-03-01T09:00:00+00:00","users":[{"id":"u_ada","email":"ada@example.com","password":"correct horse","display_name":"Ada"}]}'
curl -sS -D - -X POST $BASE/_test/import -H 'Content-Type: application/json' \
  --data-binary @/tmp/dossier-export.json

# T-P3. New container. Expected: /health 200 within 60 seconds.
# Previous dossiers may be absent. That absence passes D-08.
docker rm -f dossier-stage1
docker run --rm -d --name dossier-stage1 --network dossier \
  -e PORT=8000 -p 8000:8000 \
  -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble \
  -e TAVILY_API_KEY=local -e TAVILY_BASE_URL=http://web:8080/tavily \
  dossier-stage1
curl -sS -D - http://127.0.0.1:8000/health

# T-P4. Import the same export into the new process.
# Expected: 204, then the old token and dossier ids work. No provider call on import.
curl -sS -D - -X POST $BASE/_test/import -H 'Content-Type: application/json' \
  --data-binary @/tmp/dossier-export.json
```

Delete `/tmp/dossier-export.json` after the run. Do not commit it. Result: `NOT RUN`.

### T-R. Reliability against the mock

```sh
# T-R1. Force Nimble search, extract, and research to 500.
# Expected: a new dossier build ends failed, fields unchanged, service /health stays 200.
curl -sS -D - -X POST http://127.0.0.1:8080/_mock/faults \
  -H 'Content-Type: application/json' -H 'X-Mock-Admin: local-admin' \
  -d '{"provider":"nimble","methods":["search","extract","research"],"mode":"error"}'

# T-R2. Clear faults and read the call log.
# Expected: errored calls have cost 0. GET /health added no provider call.
curl -sS -D - -X POST http://127.0.0.1:8080/_mock/reset \
  -H 'Content-Type: application/json' -H 'X-Mock-Admin: local-admin' \
  -d '{"epoch":0}'
curl -sS http://127.0.0.1:8080/_mock/log -H 'X-Mock-Admin: local-admin'
```

Result: `NOT RUN`. Repeat with `"mode":"rate_limit"` for R-07 and inspect the log for retry count and zero cost.

## 10. Independent review checklist

Compare the Builder's implementation with each row. A teammate summary is not evidence. Result stays `NOT RUN` until a command from §9, or an equivalent recorded command, has been run.

| ID | Spec | Requirement | Result |
|---|---|---|---|
| IR-01 | §1 | A caller asks by domain. The service keeps six fields, builds in the background, supports read and refresh. HTTP only. | `NOT RUN` |
| IR-02 | §1 | Every asserted value cites a provider excerpt that supports it. | `NOT RUN` |
| IR-03 | §1, §9 | No single build spends more than 80 units. | `NOT RUN` |
| IR-04 | §1 | Contact data, people search, and fields beyond the six are absent. | `NOT RUN` |
| IR-05 | §2 | Builder's `Dockerfile` and `RUN.md` meet §2 of this plan. | `NOT RUN` |
| IR-06 | §2 | Provider access only through `web_router` / `webrouter>=0.12.0`. | `NOT RUN` |
| IR-07 | §2 | Nimble alone is enough. Tavily is optional. | `NOT RUN` |
| IR-08 | §2 | Run environment is `PORT`, `NIMBLE_API_KEY`, `NIMBLE_BASE_URL`, `TAVILY_API_KEY`, `TAVILY_BASE_URL`. | `NOT RUN` |
| IR-09 | §3.1, §3.2 | Listen on `0.0.0.0` and `PORT` (default 8080). Health within 60 seconds. | `NOT RUN` |
| IR-10 | §3.2 | `/health` is `200 {"status":"ok"}` and makes no provider call. | `NOT RUN` |
| IR-11 | §3.3 | Reset returns 204, replaces all state, and an in-flight build does not write afterwards. | `NOT RUN` |
| IR-12 | §3.4 | After the first reset, only reset and `POST /_test/clock` move the clock. | `NOT RUN` |
| IR-13 | §5 | Error status and code table, including no 5xx. | `NOT RUN` |
| IR-14 | §4 | Domain normalisation. | `NOT RUN` |
| IR-15 | §4 | Six field names, types, and citation shape. | `NOT RUN` |
| IR-16 | §4, Appendix A | Evidence and support rules. | `NOT RUN` |
| IR-17 | §6 | Signup, login, hashed passwords, non-expiring tokens. | `NOT RUN` |
| IR-18 | §6 | Bearer token required except health, `/_test/*`, signup, and login. | `NOT RUN` |
| IR-19 | §7 | Idempotency, including replay status `200`. | `NOT RUN` |
| IR-20 | §8 | Create, get, refresh, and list. Reads make no provider call. | `NOT RUN` |
| IR-21 | §8 | Fast-provider and live-Nimble build time bounds. | `NOT RUN` |
| IR-22 | §9 | Unit costs, timeout cost, and zero cost on error status. | `NOT RUN` |
| IR-23 | §10 | Export/import round trip. Restart survival is not required. | `NOT RUN` |
| IR-24 | §2, §10 | Ephemeral disk. State need not survive a container restart. | `NOT RUN` |
| IR-25 | §11 | Concurrent requests match some serial order at up to 50 in flight. | `NOT RUN` |
| IR-26 | Guide | Isolated mode is the judging run. Host-mode success does not close D-07. | `NOT RUN` |

## 11. Recording a later run

When a check is executed, add a row. Leave the original `NOT RUN` text in history. Change a result only in the same edit that adds the evidence.

| Field | Required content |
|---|---|
| Check id | For example `D-06` or `EX-02` |
| Commit | Service commit and this plan's commit |
| Command | The command, without secret values |
| Time | UTC |
| Result | `pass`, `fail`, or `not run`, plus `author-run` or `independent` |
| Evidence | Log path or output with secrets removed |
| Target | `mock web` or `live` |

No run rows exist yet. Live Nimble (R-22 and any `runway.com` capture) spends credit and needs a separate decision before anyone runs it.
