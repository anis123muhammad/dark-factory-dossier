# Dossier Stage 1: critical edge-case test cases

Status: DRAFT. Test design only; no code exists. Each case cites the requirement IDs in `requirements-checklist.md` and the spec sections. "Fake provider" means a controllable stand-in for the Nimble/Tavily endpoints reached through WebRouter, able to delay, error, time out and return empty extracts, and to log every call.

Notation: U1/U2 = two seeded users; `T1` = U1's token; `k1..` = idempotency keys.

## 1. Idempotency (A6, §7)
| ID | Steps | Expected |
|---|---|---|
| I-01 | U1 `POST /dossiers` k1 `{domain:"acme.test",extra:1}` | 202 `building` |
| I-02 | After the build is `ready`, repeat I-01 with `extra:2` | 200, body identical to the original 202 body (state still `building`); no new build, zero provider calls |
| I-03 | k1 with `{domain:"Acme.test"}` | 409 `idempotency_key_reuse` (raw casing differs) |
| I-04 | k1 with `{domain:"invalid"}` | 409, not 422 (claimed key resolved before field validation) |
| I-05 | k1 on `POST /dossiers/acme.test/refresh` | 202 (different path = first use) |
| I-06 | No token and no key | 401, not 400 |
| I-07 | Token, key missing or empty | 400 `missing_idempotency_key` |
| I-08 | Key of 256 chars | 422 |
| I-09 | U2 uses k1 with the same body | Independent of U1: treated as first use (200 because the dossier exists, no build) |
| I-10 | First use of k3 fails with 422 (bad domain), then retry k3 with a valid body | Treated as first use, succeeds |
| I-11 | 50 concurrent identical `POST /dossiers`, new domain, unused key | Exactly one 202, 49 × 200 with identical bodies, one dossier, one build |
| I-12 | Same domain, 20 concurrent requests with 20 different keys | One dossier, one build; first 202, rest 200 |
| I-13 | Refresh while a build is running | 202 with the same body, no second build |
| I-14 | Refresh with arbitrary body (malformed JSON, array) | Body ignored (see ambiguity B5) |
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
| D-07 | `{domain:5}` | 400 `malformed_request` |
| D-08 | Unparseable body, array body | 400 |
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
| A-07 | Export contains no plaintext password | Confirmed by inspection |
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
| T-02 | Live-like profile: a search that answers after 15 s, a research run after 65 s | Calls are not abandoned before 30 s; gathering continues through 120 s; build ends within 300 s |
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
| E-06 | `Acme Robotics is headquartered in São Paulo.` | `hq_city` = `São Paulo` (non-ASCII capitalised words) |
| E-07 | `Since March, Dana Ruiz became CEO of Acme Robotics.` | Nothing for `ceo` (extra capitalised run) |
| E-08 | `Acme Robotics was founded in 2014.` | `founded_year` = 2014 |
| E-09 | `Acme Robotics is reportedly in talks to raise $40M.` | Nothing (negating phrases) |
| E-10 | `Acme Robotics has raised 12 million dollars.` and `...$12M.` | `funding_total` = 12000000 |
| E-11 | A page header line `Facts:` or any header line as the only source | Never cited; the field stays `unknown` unless prose supports it |
| E-12 | Research claim `ceo:"Bob Lee"` whose citation fails Appendix A | Field stays `unknown` |
| E-13 | Citation text with a different whitespace run | Accepted only if every non-whitespace character is identical; 1 to 500 chars |
| E-14 | Two supported values for one field | One value held; every cited excerpt supports that value |
| E-15 | Every `known` field in any response has a citation that passes an independent Appendix A validator and appears verbatim in the fake provider's served text | Pass |

## 8. Export / import (A2.4 to A2.6, §10)
| ID | Case | Expected |
|---|---|---|
| X-01 | Build a dossier, export, reset, import | Same dossier id, fields, citations, `researched_at`, `spent_units`; zero provider calls |
| X-02 | Old tokens and idempotency keys keep working after import into a dirty second instance | Tokens valid; replay returns the original 200 body; failed keys reusable |
| X-03 | Import twice | Same state, no duplicates |
| X-04 | Import wrong `track`, wrong `format_version`, missing `state`, invalid state, invalid JSON | 422 or 400; destination unchanged |
| X-05 | Export mid-build, import | Dossier in last completed state, or `failed` with six `unknown` fields if none completed |
| X-06 | Export is an atomic snapshot: later writes on the source do not change it | Pass |
| X-07 | Export and import do not change the clock | Pass |

## 9. Concurrency and failure (A8.9, §11, A3.5)
| ID | Case | Expected |
|---|---|---|
| K-01 | 50 mixed concurrent requests (reads, writes, auth) | Equivalent to some serial order; no 5xx |
| K-02 | Provider returns 5xx or garbage | No 5xx from the service; build ends `ready` with partial data or `failed`; state stays consistent |
| K-03 | Refresh failure | Previous fields and `researched_at` preserved |
| K-04 | Generated ids do not collide with fixture ids (`u_1`) | Pass |

## 10. Delivery (A1)
| ID | Case | Expected |
|---|---|---|
| P-01 | Build image; run with `-e PORT=<non-8080>` and only Nimble env vars | `/health` 200 within 60 s; zero provider calls at startup |
| P-02 | Run with outbound network limited to the fake provider | Service works |
| P-03 | Confirm no provider traffic bypasses `web_router` (code and network review) | Pass |
| P-04 | `RUN.md` command builds and starts with no manual setup | Pass |
