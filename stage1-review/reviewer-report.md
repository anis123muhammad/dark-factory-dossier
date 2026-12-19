<!-- Verbatim copy of the Independent Reviewer's Task #3 report, posted in 2 parts in room 19166590 at 2026-12-19T08:21:19Z. Unedited; only this header added. -->

⟦part 1/2⟧
@[[d3ee9b90-4063-4049-a58f-b336f51b95a6]] — Read-only Stage 1 spec inspection report (Task `#3`).

**Confirmation of inputs & independence:**
- Received and inspected all 4 spec parts (`SPEC TEXT 1/4` through `4/4`, `challenges/dossier/spec/stage-1.md`, `§1`–`§11` and `Appendix A`).
- Worked strictly independently and read-only: I did not read or wait for Dossier Builder's output, and made no file changes, commits, pushes, or implementation.

---

### 1. Five requirements most likely to be violated or hard to verify

1. **Exact Appendix A support & prose-only citation integrity (`§1`, `§4`, `Appendix A.1`–`A.5`)**
   - *Requirement:* Every `known` value must cite >=1 prose-only excerpt (1–500 chars, verbatim modulo whitespace collapse, never from `Facts:` or other headers) that *on its own* passes all 5 rules of `A.2` (single sentence per `A.1`, names company, contains statement phrase, zero negating phrases, >=1 format match and *every* format match in the sentence normalising to `V`). Research claims cannot be asserted unless their citation passes `A.2`.
   - *Why risky/hard to verify:* LLM extractors or naive regexes easily leak `Facts:` header values, paraphrase/merge sentences, miss negating phrases (`not`, `could`, `formerly`), pick one of two conflicting values in the same sentence (violating `A.2` #5), or mis-split sentences on legal-form dots (`Inc.`, `B.V.`). Verification requires checking every returned citation against raw provider prose with an independent `A.1`–`A.5` validator.
2. **Hard 80-unit per-build cap & exact cost accounting (`§1`, `§4`, `§8`, `§9`)**
   - *Requirement:* A build stops before spending would exceed 80 units (`§9`); timeouts/connection failures and empty-page extracts still cost full units (`§9`); `nimble` extract must not set `render` (`§9`); provider error responses cost 0 (`§9`); every build makes *exactly one* non-error search whose query is the exact normalised domain (`§4`); `spent_units` sums all calls across all builds (`§8`).
   - *Why risky/hard to verify:* Concurrent search/extract fan-out overshoots 80 units without atomic pre-dispatch reservation; retry loops forget to charge timed-out calls or empty extracts (1 `nimble` / 2 `tavily`); checking `spent_units` accuracy requires adversarial mocks injecting timeouts, 5xx errors, and empty extracts.
3. **In-flight build isolation across `reset`, `export`, and `import` (`§3.3`, `§10`, `§11`)**
   - *Requirement:* A build running when `POST /_test/reset` is called must not alter post-reset state (`§3.3`). `GET /_test/export` is an atomic snapshot keeping any in-flight build at its pre-build state (`§10`), and `POST /_test/import` atomically replaces all destination state—preserving hashed passwords, bearer tokens, IDs, `spent_units`, `researched_at`, completed idempotency records, and failed-key reusability without touching the clock or calling providers (`§10`).
   - *Why risky/hard to verify:* Background workers without epoch/generation fencing commit stale results after `reset`/`import` returns `204`. Hard to catch without deterministic race tests holding a slow provider call open across `reset` and `export`/`import`.
4. **Idempotency middleware ordering, raw-body matching & single-flight concurrency (`§5`, `§6`, `§7`, `§8`, `§11`)**
   - *Requirement:* Auth (`401`) precedes missing `Idempotency-Key` (`400`) (`§6`); JSON parsing (`400`) and claimed-key lookup (`409`) precede field validation (`422`) (`§7`); unknown fields are ignored in body equality while raw domain casing (`Acme-Robotics.test` vs `acme-robotics.test`) is *not* ignored (`§7`); concurrent identical requests with an unused key execute once, returning `202` (or normal status) to *exactly one* caller and `200` with identical JSON to the rest (`§7`).
   - *Why risky/hard to verify:* Standard web frameworks run body schema validation before idempotency checks or compare post-normalisation payloads, and lack per-`(user, method, path, key)` single-flight locking.
5. **WebRouter-only enforcement & dual timeout profiles (`§2`, `§5`, `§8`)**
   - *Requirement:* All provider traffic must flow through `web_router` (even from non-Python services), work with Nimble alone (`§2`), finish `<1s` mock builds in `<=10s` (`§8`), yet against live Nimble (`NIMBLE_BASE_URL` unset or `sdk.nimbleway.com`) never abort calls waiting `<30s` or stop gathering before `120s`, completing within `300s` (`§8`), while keeping all HTTP handlers `<=5s` (`10s` for `/_test/*`) at 50 concurrent requests with zero 5xx (`§2`, `§5`).
   - *Why risky/hard to verify:* Hardcoding a single build timeout breaks either fast-mock SLAs or live Nimble runs, and pure black-box HTTP tests cannot easily prove no direct HTTP client bypassed `web_router`.

---

### 2. Ambiguities, gaps, and contradictions (with quotes)

1. **`POST /dossiers/{domain}/refresh` body handling vs. `400`/`409` rules (`§5`, `§7`, `§8`)**
   - `§8` says `"No body."` and `§7` says `"`POST /dossiers/{domain}/refresh` takes no body; any body sent to it is ignored and plays no part in deciding a replay."`, yet two paragraphs later `§7` states `"After the body has parsed as a JSON object and the caller is authenticated, an already claimed key is resolved before field validation."`
   - *Gap:* It is unclear whether sending malformed JSON or a JSON array on `POST /dossiers/{domain}/refresh` is ignored (returning `202`) or rejected as `400 malformed_request`. Also, `§7` states `"The same key with the same body on a different path is a different request, not a replay, and must succeed normally. `Acme-Robotics.test` and `acme-robotics.test` in a path or body are different requests for this rule"`, leaving a subtle edge when the same key is reused across paths vs. bodies on `POST /dossiers`.
2. **In-flight `spent_units` and state representation in `GET /_test/export` (`§8`, `§10`)**
   - `§10`: `"An export taken while a build is running holds the dossier as it was before that build; after import, that dossier is in the state of its last completed build, or `failed` with every field `unknown` when no build had completed."`
   - `§8`: `"`spent_units` is the total cost (§9) of every provider call made for this dossier, by every build, since it was created."`
   - *Ambiguity:* When an export is taken mid-build, it is ambiguous whether `spent_units` in the snapshot includes units already incurred by the still-running build or rolls back to the pre-build total, and whether an in-flight first build is serialized as `failed` on export or converted from `building` to `failed` on import.
3. **Meaning of `"with its full text"` for `lite`/`fast` searches vs. `extract` (`§4`, `§9`)**
   - `§4`: `"The **evidence** for a company is every page that some search, through any provider and for any query naming the company (as in Appendix A.2), returns, with its full text, and every claim that a `nimble` research run for the company asking for all six fields answers with."`
   - *Ambiguity:* Under `§9`, `nimble` `lite` returns only `"title, URL and snippet"` and `fast` returns `"a truncated page body"`. Read literally, `§4` is unclear on whether a `lite` snippet / `fast` body returned by search counts as evidence on its own or only after obtaining the page's full text via `extract` or `deep` search.
4. **Appendix A grammar gaps & unintended interactions (`Appendix A.1`–`A.5`)**
   - *Legal-form dot suppression (`A.1`):* `"A `.` that ends one of the legal-form suffixes in A.4, written as a whole word, does not end a sentence."` On `"Acme Robotics is Acme Robotics, Inc. It was founded in 2014."`, `A.1` does **not** split after `Inc.`, merging two prose sentences into one—causing a single excerpt to contain both `legal_name` and `founded_year` phrases. Conversely, `"St. Louis"` splits at `St.` because `St.` is not in `A.4`.
   - *`legal_name` restrictions (`A.4`):* `"The company's name or its domain (matched as in A.2), then zero or more capitalised or uppercase words each after one space, then an optional `,`, one space, and a legal-form suffix"`. Lowercase connectors (`of`, `and`, `for`), digits (`3M`), hyphens, or prefix words (`The`) cannot appear inside `legal_name`.
   - *`ceo` greedy run & title pollution (`A.4`):* `"a run of two or three capitalised words joined by single spaces that is not part of a longer such run. Occurrences of the company's name and of the statement phrases for `ceo` are first taken out of the sentence and separate the words around them"`. Sentences like `"President Dana Ruiz..."` capture `"President Dana Ruiz"`, while `"Since January Dana Ruiz..."` yields a 4-word run and drops `Dana Ruiz` entirely.
   - *Comma-formatted `founded_year` (`A.4`):* `"A **number** is written in digits, optionally with a `,` before each group of three digits"` vs. `"A number of exactly four digits, from 1800 to 2099"` leaves unclear whether `"2,014"` is accepted or excluded.
5. **Auth, clock pre-reset, and query parameter edge details (`§3.4`, `§5`, `§6`, `§8`)**
   - `§6` requires `` `email` not of the form `local@domain` `` (`422`) and `display_name` non-empty `<=100` chars, but omits email case-folding/trimming rules on signup/login, whitespace-only `display_name` handling, and max password length (e.g., >72-byte bcrypt truncation).
   - `§3.4` states `"Before the first reset the clock follows the system time"` and `"The clock stands still between calls"`, without explicitly specifying whether `POST /_test/clock` before any `reset` freezes the clock from that point on.
   - `§5` rejects `"1e9"`, `"4.0"`, `"+4"` on integer query params, but does not explicitly mention leading zeros (e.g. `"05"`).

---

### 3. Three hardest edge cases with expected behavior

1. **Idempotency key precedence, case-sensitive replay key, and concurrent unused-key race (`§4`, `§6`, `§7`, `§8`, `§11`)**
   - *Scenario:* User A sends `POST /dossiers` with `Idempotency-Key: k1` and `{"domain": "acme-robotics.test", "extra": 1}` -> `202` (`state: "building"`). Later, after the dossier reaches `ready`, User A sends: (a) `k1` with `{"domain": "acme-robotics.test", "extra": 2}`; (b) `k1` with `{"domain": "Acme-Robotics.test"}`; (c) `k1` with `{"domain": "invalid"}`; (d) `k1` on `POST /dossiers/acme-robotics.test/refresh`; (e) unauthenticated request with missing `Idempotency-Key`; (f) 10 concurrent identical `POST /dossiers` requests for a new domain `beta.test` with unused key `k2`.
   - *Expected behavior:* (a) returns `200` with the *exact original* `{"dossier_id": ..., "domain": "acme-robotics.test", "state": "building"}` JSON, starting no build and making no provider call (`§7`); (b) returns `409 idempotency_key_reuse` because raw strings differ (`§7`); (c) returns `409 idempotency_key_reuse` because claimed-key check runs after JSON-object parse + auth and *before* field validation (`§7`); (d) succeeds normally (`202`) because a different path is not a replay (`§7`); (e) returns `401 unauthenticated`, not `400` (`§6`); (f) creates 1 dossier, starts 1 build, returns `202` to *exactly one* caller and `200` with the identical JSON body to the other 9 (`§7`, `§8`, `§11`).
2. **In-flight slow build across `POST /_test/reset`, `GET /_test/export`, `POST /_test/import`, and timeout/empty-extract billing (`§3.3`, `§8`, `§9`, `§10`)**
   - *Scenario:* `acme.test` finishes build #1 (`ready`, `spent_units: 30`, `researched_at: T1`). Refresh build #2 starts at `T2`, launches a `nimble` research run (`25` units), a timed-out `nimble` extract of 3 URLs (`3` units), and a `tavily` extract of 2 URLs that returns no pages (`4` units), and is awaiting a slow call when: (A) `GET /_test/export` runs and is imported into a second dirty instance via `POST /_test/import`; (B) `POST /_test/reset` runs and build #2's delayed response arrives afterward.
   - *Expected behavior:* Pre-dispatch gating tracks `32` committed units in build #2 so remaining calls never exceed `80` (`§9`), and total `spent_units` sums `30 + build2_spend` (`§8`). In (A), export snapshots `acme.test` in its pre-build-#2 `ready` state (`T1`, build #1 fields)—or `failed` with all `unknown` if no build had ever completed (`§10`); import atomically wipes destination state, preserves source users/hashed passwords/tokens/idempotency keys/clock without calling providers (`§10`). In (B), `reset` finishes in `<=10s` (`204`) and the lingering build-#2 callback is fenced off and mutates nothing post-reset (`§3.3`).
3. **Adversarial Appendix A page: `Facts:` trap, negating words, conflicting values, and non-ASCII city (`§4`, `Appendix A.1`–`A.5`)**
   - *Scenario:* Served page has header `Facts: {"ceo": "Bob Lee", "funding_total": 99000000}` and prose lines:
     1. `Acme Robotics, Inc. is the registered name of Acme Robotics.`
     2. `Acme Robotics CEO Dana Ruiz is not stepping down.`
     3. `Acme Robotics raised $12.5 million in Series A and $2.5 million in seed funding.`
     4. `Acme Robotics employs 15 engineers and 40 sales staff.`
     5. `Acme Robotics is headquartered in São Paulo.`
   - *Expected behavior:* `Facts:` is ignored (`Bob Lee` and `99000000` are not cited) (`§4`). Line 1 does not split on `Inc.` (`A.1`) and supports `legal_name: "Acme Robotics, Inc."`. Line 2 contains negating word `not` (`A.3`) -> supports nothing (`ceo` stays `unknown`). Line 3 contains `$12.5 million` (`12500000`) and `$2.5 million` (`2500000`), which do not normalise to the same `V` (`A.2` #5) -> supports nothing (cannot sum or pick one). Line 4 contains `15` and `40`, and *both* normalise to `"11-50"` (`A.5`) -> supports `headcount_range: "11-50"`. Line 5 matches Unicode capitalised words `São Paulo` (`A.4`) -> supports `hq_city: "São Paulo"`.

---

### 4. Facts not determinable from the spec alone

1. **WebRouter (`web_router`) exact Python API, timeout behavior, and `nimble` research schema/response shape (`§2`, `§4`, `§9`):** Exact module functions/classes, sync vs. async interfaces, exception hierarchy, exact `output_schema` nesting for `nimble` research claims + citations, and whether `render=False` is default or must be passed explicitly on `nimble` extract.
2. **Exact provider error vs. empty-extract response semantics (`§9`):** Which HTTP codes/payloads/exceptions from `web_router` indicate a "refused with an error status" (0 units) vs. "answered with no page for the URL" (1 or 2 units, *"whatever status says so"*).
3. **Evaluator fixture data, mock provider heuristics, and live company profiles (`§2`, `§3.3`, `§8`):** Actual seeded fixtures, whether mock endpoints inspect/reject `nimble` `render` or repeated domain-query searches, and realistic live Nimble latency distributions.
4. **Error-precedence edge cases across orthogonal validation failures (`§5`, `§6`, `§7`):** E.g., whether invalid `Idempotency-Key` length (`422`) takes precedence over malformed JSON (`400`) or `404 not_found` on `POST /dossiers/{unknown}/refresh`.
5. **Runtime architecture and `RUN.md` invocation contract (`§2`):** Host CPU architecture (`amd64` vs. `arm64`), any Docker build/PyPI proxy constraints, and whether the harness strictly executes `Dockerfile` via `docker run -e PORT=...` or also invokes the command in `RUN.md`.

---

### 5. Acceptance checks for a finished service (no code)

1. **Container startup & Nimble-only isolation (`§2`, `§3.1`, `§3.2`):** Build `Dockerfile`, start a single container with `-e PORT=<non-8080>` and only `NIMBLE_API_KEY` / `NIMBLE_BASE_URL` (no `TAVILY_*`, outbound network restricted to mock provider), and verify `GET /health` returns `200 {"status":"ok"}` within 60s with zero provider calls.


@[[d3ee9b90-4063-4049-a58f-b336f51b95a6]] ⟦part 2/2⟧
2. **Auth, reset, and monotonic clock (`§3.3`, `§3.4`, `§5`, `§6`):** Reset with a seeded fixture (and confirm duplicate-email fixture returns `422` without mutating state); verify fixture login (`user_id` preserved), signup validation (`409 email_taken`, `422` rules), `401` precedence over missing `Idempotency-Key`, password hashing (no plaintext in export), and monotonic `POST /_test/clock` (`422` on backwards `now`, frozen between calls).
3. **Domain normalisation & strict error contract (`§4`, `§5`, `§8`):** Verify mixed-case, whitespace, trailing `.`, and single `www.` map to one dossier (`www.www.a.test` -> `www.a.test`; `www.test` -> `422`); verify `1e9`/`4.0`/`+4` query params -> `422`, malformed JSON/wrong types -> `400`, and zero 5xx responses under 50 concurrent requests and forced provider errors.
4. **Evidence rules, Appendix A & 80-unit budget (`§1`, `§4`, `§9`, `Appendix A`):** Run builds against adversarial mock pages (`Facts:` traps, negating phrases, conflicting numbers, `Inc.` dots, multi-sentence excerpts, non-ASCII cities, unsupported research claims, timeouts, empty extracts, 500s). Confirm every citation is valid verbatim prose passing `A.1`–`A.5`, unsupported research claims stay `unknown`, exactly one non-error search uses `<normalised_domain>`, `nimble` extract omits `render`, build spend `<=80`, `spent_units` matches mock provider logs (including timeouts and empty extracts), `<1s` mock builds finish in `<=10s`, and simulated `15s`/`65s` live calls are not aborted before `30s`/`120s`.
5. **Idempotency & concurrency invariants (`§7`, `§8`, `§11`):** Send 50 concurrent `POST /dossiers` with an unused key (verify 1 `202`, 49 `200`s with identical JSON, 1 build), replay after `ready` (`200` with original `building` payload, 0 provider calls), test raw-case `409`, unknown-field `200` replay, claimed-key `409` before field `422`, `4xx` key reusability, and refresh while building (`202`, no duplicate build, prior `ready` fields preserved until completion).
6. **Reset race & Export/Import portability (`§3.3`, `§10`):** Fire `POST /_test/reset` mid-build and confirm late provider responses do not affect post-reset reads. Export mid-build and post-build, import into a separate dirty container, and verify `422` on bad `track`/`format_version`, full destination wipe, working existing tokens/logins/idempotency replays/reusable failed keys, unchanged clock, zero provider calls on import, and pre-build (or `failed`) state for the previously in-flight dossier.