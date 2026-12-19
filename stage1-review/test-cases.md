# Dossier Stage 1: critical edge-case test cases

Status: v2.2 DRAFT (adds section 12, WebRouter 0.19.0 configuration cases). Test design only; no code exists. Each case cites the requirement IDs in `requirements-checklist.md` and the spec sections. "Fake provider" means a controllable stand-in for the Nimble/Tavily endpoints reached through WebRouter, able to delay, error, time out and return empty extracts, and to log every call.

Notation: U1/U2 = two seeded users; `T1` = U1's token; `k1..` = idempotency keys.

## 1. Idempotency (A6, §7)
| ID | Steps | Expected |
|---|---|---|
| I-01 | U1 `POST /dossiers` k1 `{domain:"acme.test",extra:1}` | 202 `building` |
| I-02 | After the build is `ready`, repeat I-01 with `extra:2` | 200, body identical to the original 202 body (state still `building`); no new build, zero provider calls |
| I-03 | k1 with `{domain:"Acme.test"}` | 409 `idempotency_key_reuse` (raw casing differs) |
| I-04 | k1 with `{domain:"invalid"}`; also k1 with `{domain:5}` | 409 for both, not 422 or 400: the body parses as an object, differs from the first, and a claimed key is resolved before field validation (§7). `{domain:5}` with an UNCLAIMED key is D-07 (400) |
| I-05 | k1 on `POST /dossiers/acme.test/refresh` | 202 (different path = first use) |
| I-06 | No token and no key | 401, not 400 |
| I-07 | Token, key missing or empty | 400 `missing_idempotency_key` |
| I-08 | Key of 256 chars | 422 |
| I-09 | U2 uses k1 with the same body | Independent of U1: treated as first use (200 because the dossier exists, no build) |
| I-10 | First use of k3 fails with 422 (bad domain), then retry k3 with a valid body | Treated as first use, succeeds |
| I-11 | 50 concurrent identical `POST /dossiers`, new domain, unused key | Exactly one 202, 49 × 200 with identical bodies, one dossier, one build |
| I-12 | Same domain, 20 concurrent requests with 20 different keys | One dossier, one build; first 202, rest 200 |
| I-13 | Refresh while a build is running | 202 with the same body, no second build |
| I-14 | Refresh with an arbitrary body (malformed JSON, a JSON array, an object) | 202 (or the 200 replay): the body is ignored and plays no part in replay decisions (§7: "takes no body; any body sent to it is ignored") |
| I-15 | Body differs only by unknown fields or key order | Replay (200) |

## 2. Domain and validation (A3, §4, §5)
| ID | Input | Expected |
|---|---|---|
| D-01 | `Acme-Robotics.TEST.`, `www.acme-robotics.test`, ` acme-robotics.test ` | All map to one dossier; response domain is `acme-robotics.test` |
| D-02 | `www.www.a.test` | Normalises to `www.a.test` (one `www.` removed) |
| D-03 | `www.test` | Normalises to `test` (single label) → 422 |
| D-04 | `https://acme.test`, `acme.test/path`, `-a.test`, `a-.test`, 64-char label, 254-char host, `a..test` | 422 each |
| D-05 | Path domain on `GET /dossiers/{domain}` with mixed case and trailing dot | Resolves to the same dossier; unknown → 404 |
| D-06 | `limit` 0, 201, `4.0`, `1e9`, `+4`, `abc`; `offset` -1 | 422 |
| D-06b | `limit=05`, `offset=00` | Accepted (plain decimal digits, §5) as 5 and 0 |
| D-07 | `{domain:5}` | 400 `malformed_request` |
| D-08 | Unparseable body (400); top-level JSON array on `POST /dossiers` | 400 for unparseable. For the array, 400 is our reading (§5: "a field of the wrong JSON type" and §7 requires the body to parse as a JSON object); the spec does not state it verbatim, so treat as an assumption |
| D-09 | Unknown query params and unknown body fields | Ignored |
| D-10 | List ordering and paging: 3 dossiers, `limit=1`, `offset=1`, `q` case-insensitive on domain and `legal_name`, empty `q` | Ordered by domain asc; correct `has_more` |

## 3. Auth (A4, §6)
| ID | Case | Expected |
|---|---|---|
| A-01 | Signup valid | 201 with token |
| A-02 | Duplicate email (also different case if B12 is resolved so) | 409 `email_taken` |
| A-03 | Password of 7 chars; email `a@`; empty or 101-char display name | 422 each |
| A-04 | Login wrong password / unknown email | 401 `unauthenticated` |
| A-05 | Seeded user logs in; `user_id` equals fixture id | 200 |
| A-06 | Two tokens for one account both valid; unknown or malformed token | 200 / 401 |
| A-07 | Export contains no plaintext password | Inspect the export. Derived from §6 (no plaintext storage) and §10 (hashed-password login); not stated for exports verbatim |
| A-08 | 50 concurrent logins | All within 5 s; no 5xx |

## 4. Clock and reset (A2, §3.3, §3.4)
| ID | Case | Expected |
|---|---|---|
| C-01 | Reset with fixture; duplicate emails | 204 / 422 with state unchanged |
| C-02 | Reset clears dossiers, users, idempotency records, imported state | Only the fixture remains |
| C-03 | `POST /_test/clock` with an earlier `now` | 422, clock unchanged |
| C-04 | Two requests with no clock call between | Same timestamp |
| C-05 | `researched_at` equals the clock time at build start | Exact match |
| C-06 | Reset 2 s into a build whose provider calls are still in flight, then wait for them | Post-reset reads show only the fixture: no dossier, no spend, no idempotency records |
| C-07 | Reset completes in ≤ 10 s with a large fixture | Pass |

## 5. Budget and cost (A8, §9)
| ID | Case | Expected |
|---|---|---|
| B-01 | Normal build against the fake provider | `spent_units` ≤ 80 and equals the sum of the provider-log costs |
| B-02 | Every call times out | Spend ≤ 80 (timeouts charged); build ends `failed`; fields unchanged |
| B-03 | Provider answers an error status to a call | That call costs 0 |
| B-04 | `extract` of N URLs with no page returned | Costs N (nimble) or 2N (tavily) |
| B-05 | 79 units spent, next planned call costs 2 | Call trimmed or skipped; total never exceeds 80 |
| B-06 | Exactly one successful search whose query equals the normalised domain; retried after an error; never duplicated | Verified from the provider log |
| B-07 | Nimble extract request | Does not set `render` |
| B-08 | Parallel fan-out | Reservation is atomic; total never exceeds 80 under concurrency |
| B-09 | Refresh | Calls providers again; spend added to `spent_units`; dossier total spans all builds |
| B-10 | Research run | Costs 25 once at start; polling free |
| B-11 | Tavily absent or failing | Research still completes via Nimble |

## 6. Timing (A8.7)
| ID | Case | Expected |
|---|---|---|
| T-01 | All fake-provider calls answer in under 1 s | Build ends within 10 s |
| T-02 | Live-provider timing rules (§8 apply only when `NIMBLE_BASE_URL` is unset or its host is `sdk.nimbleway.com`). Hard to run with a fake: with the variable unset WebRouter calls real Nimble, and a stand-in host needs DNS plus a TLS certificate trusted inside the image. Run it either against live Nimble with the real key, or verify the 30 s / 120 s / 300 s logic by code review | Calls are not abandoned before 30 s; gathering is not stopped for time within the first 120 s; the build ends `ready` or `failed` within 300 s. Against any other base URL the spec states only the 1 s to 10 s rule (T-01) |
| T-03 | 50 concurrent reads during a build | Every request within 5 s; no 5xx |

## 7. Evidence and Appendix A (A7, §4, Appendix A)
Use a page whose header is `Facts: {"ceo":"Bob Lee","funding_total":99000000}` and whose prose lines are listed; the company is `acme-robotics.test`.
| ID | Prose line | Expected |
|---|---|---|
| E-01 | `Acme Robotics, Inc. is the registered name of Acme Robotics.` | `legal_name` = `Acme Robotics, Inc.`; the dot of `Inc.` does not split the sentence |
| E-02 | `Acme Robotics CEO Dana Ruiz is not stepping down.` | Nothing for `ceo` (negating phrase `not`) |
| E-03 | `Acme Robotics raised $12.5 million in Series A and $2.5 million in seed funding.` | Nothing (two different values) |
| E-04 | `Acme Robotics employs 15 engineers and 40 sales staff.` | `headcount_range` = `11-50` (both numbers in one range) |
| E-05 | `Acme Robotics employs 120 people across 3 offices.` | Nothing (120 and 3 fall in different ranges) |
| E-06 | `Acme Robotics is headquartered in São Paulo.` (text in Unicode NFC, so `ã` is one lowercase letter) | `hq_city` = `São Paulo` (non-ASCII capitalised words). Do not add an NFD variant: in NFD the combining mark is not a letter, so a literal engine would return `Sa`; that is implementation-defined and not asserted |
| E-07 | `Since March, Dana Ruiz became CEO of Acme Robotics.` | Nothing for `ceo` (extra capitalised run) |
| E-08 | `Acme Robotics was founded in 2014.` | `founded_year` = 2014 |
| E-09 | `Acme Robotics is reportedly in talks to raise $40M.` | Nothing (negating phrases) |
| E-10 | Two pages: `Acme Robotics has raised 12 million dollars.` and `Acme Robotics has raised $12M.` | `funding_total` = 12000000 from each |
| E-11 | Page text whose FIRST lines are the header `Facts: {"ceo":"Bob Lee"}` then an empty line, then prose with no CEO statement | `ceo` stays `unknown`; the header is never cited. Variant E-11b: a line `Facts: {...}` appearing AFTER the first empty line is prose, so it is citable only if it passes Appendix A (it will not, having no company name and phrase) |
| E-12 | Research claim `ceo:"Bob Lee"` whose citation fails Appendix A, and no search page supports any `ceo` | `ceo` stays `unknown`. (If some other evidence does support a `ceo`, the field is `known` from that evidence, §4) |
| E-13 | Served text `Acme  Robotics\nwas founded in 2014.` | An excerpt is valid iff it equals a substring of the served text with each whitespace run either kept or written as one space (`Acme Robotics was founded in 2014.` is valid and is a single sentence, since A.1 judges single-sentence after whitespace runs become one space; `AcmeRobotics was founded in 2014.` is NOT valid, because a whitespace run may become one space but may not vanish), 1 to 500 chars (§4). Citing within one line is our own policy (B8), not a spec rule |
| E-14 | One page with `Acme Robotics was founded in 2014.` and another with `Acme Robotics was founded in 2015.` | `founded_year` holds one of 2014 or 2015, deterministically; every citation on it supports that value (§4) |
| E-15 | For every `known` field in any response: each citation passes an independent Appendix A validator, its excerpt matches the served prose under the E-13 rule (whitespace may collapse), it is not from a header line, `url` is the page it was served for and `provider` is the provider that served it | Pass |

## 8. Export / import (A2.4 to A2.6, §10)
| ID | Case | Expected |
|---|---|---|
| X-01 | Build a dossier, export, reset, import | Same dossier id, fields, citations, `researched_at`, `spent_units`; zero provider calls |
| X-02 | Import an export into a second instance that holds its own users, tokens and dossiers | The exporter's tokens work; the destination's own old tokens now give 401 (import removes all previous destination data and credentials, §10); a replay of a completed key returns status 200 with the original response body (which may be the original 202 body); failed keys are reusable |
| X-03 | Import twice | Same state, no duplicates |
| X-04 | Import: invalid JSON; wrong `track`; wrong `format_version`; missing `state`; invalid `state` | Invalid JSON → 400 `malformed_request` (§5, §10). The other four → 422 `validation_failed`. Destination unchanged in every case |
| X-05 | Export mid-build, import | Dossier in last completed state, or `failed` with six `unknown` fields if none completed |
| X-06 | Export is an atomic snapshot: later writes on the source do not change it | Pass |
| X-07 | Export and import do not change the clock | Pass |

## 9. Concurrency and failure (A8.9, §11, A3.5)
| ID | Case | Expected |
|---|---|---|
| K-01 | 50 mixed concurrent requests (reads, writes, auth) | Equivalent to some serial order; no 5xx |
| K-02 | Provider returns 5xx or garbage | No 5xx from the service; build ends `ready` with partial data or `failed`; state stays consistent |
| K-03 | Refresh where provider calls fail with a recorded mix: for example 2 calls refused with an error status and 1 call that times out | `state` is `failed` only if NO call succeeded; previous fields and `researched_at` preserved; `spent_units` rises by the units of the timed-out call only (error-status calls cost 0). Expected total is computed from that mix |
| K-04 | Generated ids do not collide with fixture ids (`u_1`) | Pass |

## 10. Delivery (A1)
| ID | Case | Expected |
|---|---|---|
| P-01 | Build image; run with `-e PORT=<non-8080>` and only Nimble env vars | `/health` 200 within 60 s; zero provider calls at startup |
| P-02 | Run with outbound network limited to the fake provider | Service works |
| P-03 | Confirm no provider traffic bypasses `web_router` (code and network review) | Pass |
| P-04 | `RUN.md` command builds and starts with no manual setup | Pass |

## 11. Added after the Builder's Task #4 review (ID prefix N-)
| ID | Case | Expected |
|---|---|---|
| N-01 | Set clock T1, start a build with a slow fake; advance the clock to T2 with `POST /_test/clock`; build completes | `researched_at` = T1, the clock time when the request that started the build was received (§8) |
| N-02 | `GET` a dossier during a refresh build | `state:"building"`, previous fields and previous `researched_at` |
| N-03 | First build fails (every call errors) | `state:"failed"`, `researched_at:null`, six `unknown` fields |
| N-04 | After N-03, `POST /dossiers` again for the same domain | 200 with `state:"failed"`; no build started (a dossier exists). Only `refresh` starts a new build |
| N-05 | Replay a refresh key | 200 with the original 202 body; no provider call |
| N-06 | Concurrent refreshes with different keys, plus `POST /dossiers`, during one build | One build only |
| N-07 | `POST /dossiers/x.test/refresh` with key k9 while `x.test` does not exist; then `POST /dossiers` for `x.test`; then repeat the same refresh request with k9 | First: 404 and the key is reusable (a 4xx failure is treated as a first use). Third: 202 (a new first use), not a replayed 404 |
| N-08 | Complete a request with key k1; `POST /_test/reset` with the same users; log in again to get a new token; replay k1 with the same body | First use again (state was cleared, tokens were wiped by reset) |
| N-09 | 255-char key accepted; 256 rejected (I-08) | New domain: 202 (255-char key); 422 (256). If the domain already exists the 255-char request returns 200 |
| N-10 | Two concurrent signups with the same email | One 201, one 409 `email_taken` |
| N-11 | Each refresh build makes exactly one successful domain-query search | Verified in the provider log per build |
| N-12 | Research request content | Query contains the domain; output-schema property names are the six field names (§9) |
| N-13 | `POST /_test/clock` with `now` equal to the current time; with no offset; with a non-string | 204; 422; 400 |
| N-14 | Clock call before any reset | Per ambiguity B6; record observed behaviour, do not assert |
| N-15 | Import, then reset | Reset clears everything including imported state |
| N-16 | 51 dossiers, `GET /dossiers` with no `limit` | 50 items, `has_more:true`; each item has `dossier_id, domain, state, legal_name, researched_at, spent_units` |

### Appendix A boundaries (N-A prefix; all expected values follow Appendix A and the §4 ranges)
| ID | Prose (company `acme-robotics.test`) | Expected |
|---|---|---|
| N-A01 | `Acme Robotics employs 10 people.` / `11` / `50` / `51` / `200` / `201` | `1-10` / `11-50` / `11-50` / `51-200` / `51-200` / `201-500` |
| N-A02 | `Acme Robotics employs 10000 people.` / `10001` | `5001-10000` / `10001+` |
| N-A03 | `Acme Robotics employs 1,200 people.` | `1001-5000` |
| N-A04 | `Acme Robotics has 51-200 employees.` | `51-200` (a stated range holds two numbers, both in `51-200`) |
| N-A05 | `Acme Robotics has 50-60 employees.` | Nothing (50 in `11-50`, 60 in `51-200`) |
| N-A06 | `Acme Robotics employs 0 people.` / `12.5 people` | Nothing (number must be 1 or more with no decimal part) |
| N-A07 | `Acme Robotics was founded in 1799.` / `1800` / `2099` / `2100` | Nothing / 1800 / 2099 / nothing |
| N-A08 | `Acme Robotics raised €12M.` | Nothing (other currency is not an amount) |
| N-A09 | `Acme Robotics raised US$12 million.` / `USD 12 million` / `$1.5k` / `$12bn` / `12,000,000 US dollars` | 12000000 / 12000000 / 1500 / 12000000000 / 12000000 |
| N-A10 | `Acme Robotics raised $0.0005 million.` / `$0.0000005 million` | 500 (whole dollars) / nothing (0.5 dollar is not a whole number, so it is not a value, A.5). Implementer note: use exact decimal arithmetic, not floats; `0.0005 * 1e6` can evaluate to 500.00000000000006 in floating point and fail the whole-dollar test |
| N-A11 | `Acme Robotics GmbH is the legal name of Acme Robotics GmbH.` / `Acme Robotics Inc is the legal name.` | First: `legal_name` = `Acme Robotics GmbH` (suffix needs no comma). Second: nothing, since `Inc` without the dot is not a listed suffix |
| N-A12 | `Acme Robotics is based in Lisbon, Portugal.` | `hq_city` = `Lisbon` |
| N-A13 | `Acme Robotics is headquartered in the city of Lisbon.` | Nothing (no capitalised word directly after the phrase and one space) |
| N-A14 | `Acme Robotics CEO: Sam Ortiz.` | `ceo` = `Sam Ortiz` (spec example) |
| N-A15 | `Acme Robotics CEO Anna Maria De Souza.` | Nothing (a run of four capitalised words is not a name) |
| N-A16 | `Acme Robotics is notable for its work, founded in 2014.` | `founded_year` = 2014 (`notable` does not contain the whole word `not`) |
| N-A17 | `Acme Robotics CEOs Dana Ruiz and Sam Ortiz met.` | Nothing: `CEOs` is not the phrase `CEO` (whole-word match), so there is no `ceo` statement phrase |
| N-A18 | `ACME ROBOTICS was founded in 2014.` | Matches the company name case-insensitively |
| N-A19 | Excerpt `Acme Robotics was founded in 2014. It is in Lisbon.` | Not a single sentence, so it supports nothing |
| N-A20 | A prose sentence of 501+ characters that states a supported value | The field must still be `known` (§8: known exactly when the evidence supports a value). The excerpt cited must be at most 500 characters and must itself pass A.2 as a single sentence, so the service has to cite a shorter substring that still names the company and contains the phrase and value. If no such substring exists, the evidence cannot be cited and the case shows an open spec question to record |
| N-A21 | Page where the first line is not `Name: value` | No header; the whole text is prose |
| N-A22 | Header that ends at the first empty line | Lines after it are prose |

## 12. WebRouter 0.19.0 configuration (v2.2; references C5 and mock-test/)
Local stub provider with request counter; "reqs" = stub hits for one logical call.
| ID | Case | Expected | Evidence status |
|---|---|---|---|
| W-01 | Service dependency manifest | `webrouter==0.19.0` exact; Python >=3.11 | by inspection |
| W-02 | Nimble returns 503 for a search/extract | 1 req (max_retries=0); classified refused (original NimbleStatusError), cost 0 | mock-verified |
| W-03 | Nimble returns 400 | 1 req; refused, cost 0 | mock-verified |
| W-04 | Connection accepted then closed | 1 req; original NimbleConnectionError; kind is `upstream` and must not be used; unanswered, charged | mock-verified |
| W-05 | Reply slower than the configured timeout | 1 req; original NimbleTimeoutError; unanswered, charged | mock-verified |
| W-06 | Extract answered 200 with status other than success | ExtractFailedError, original None; answered, no page, charged | mock-verified |
| W-07 | Research create 503 / timeout | exactly 1 create request; 503 cost 0, timeout cost 25; never 3 runs | mock-verified |
| W-08 | Extract with N URLs | N separate single-URL calls (never one multi-URL call) | by inspection |
| W-09 | `timeout` passed to research as float | no TypeError; (httpx.Timeout object is not used for research) | mock-verified (negative case) |
| W-10 | `search(timeout=)` raises BudgetExceededError | service handles it without a 5xx; no unreserved spend | mock-observed; handling by design |
| W-11 | Live Nimble (NIMBLE_BASE_URL unset): call waiting < 30 s | not abandoned; build ends ready/failed within 300 s | NOT verified (U2, U4) |
| W-12 | Grader mock refusal / no-page response shapes | classification still correct | NOT verified (U1) |
| W-13 | A redirect from Nimble | handled without crash (0.19.0 raises) | NOT verified (U3) |
