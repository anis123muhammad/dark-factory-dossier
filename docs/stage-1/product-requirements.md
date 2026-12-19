# Stage 1 Product Requirements and Evidence Document — Dossier

- **Task:** Issue #1 — Stage 1 Product Requirements and Evidence Review
- **Author:** DengYan He (`Hed1an`) · Product Requirements & Evidence Review
- **Branch:** `docs/stage-1-product-requirements`
- **Deliverable path:** `docs/stage-1/product-requirements.md`
- **Source of truth:** [`challenges/dossier/spec/stage-1.md`](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md) (`sha256: 2be81175bdafd36b8c6eb47f3467e0046b717d26d877bca9b382687dd45a2d43`)
- **Version:** v1.2 (Red-Team Audited)
- **Scope:** Product requirements, API UX contract, and evidence rules only. No implementation code, no Stage 2 UI, no Docker/QA verification plan (Issue #2), no Nimble/WebRouter integration spec or provider pricing schedule (Issue #3).

---

## 1. Product summary & Stage 1 scope

**Dossier** is a containerized HTTP company research service (Stage 1: API only). Given a company's web domain, it researches the company in the background via WebRouter (`nimble` default; `tavily` optional) and maintains a **dossier** of exactly **six fields**, each backed by verbatim supporting citations. A dossier is built asynchronously, read any number of times without additional provider calls, and refreshed on request.

### Global invariants (all operations, including concurrency & retries)
1. **Strict citation grounding (§1):** Every asserted value cites at least one verbatim excerpt served by a provider endpoint to this service, and that excerpt supports the value under Appendix A. No citation may be invented, reworded, or attached to a value it does not support.
2. **Hard build budget (§1, §9):** No single build spends more than **80 units**. A build stops making provider calls before spending would exceed 80 units and completes with the evidence gathered so far.
3. **Clean-room build (§1):** Build only from the supplied requirements. Source code, API documentation, and schemas from existing products in this domain must not be used (WebRouter's own documentation is permitted).

### Explicitly out of scope for Stage 1
- Frontend / UI / dashboard (deferred to Stage 2).
- Contact data, people search, and any company fields other than the six listed in §2.2.
- Email verification, password reset, refresh tokens, and role management.
- Docker/container setup, `/health` and `/_test/*` verification scripts, and QA test plans (Issue #2 — Larry D. Ross, `docs/stage-1/qa-verification-plan.md`).
- WebRouter / Nimble / Tavily SDK configuration, env vars, per-call provider cost schedule, and timeout tuning (Issue #3 — Raghvendra Dubey, `docs/stage-1/nimble-webrouter-research.md`).
- Writing scored service code or editing BAND agent mandates (BAND agents only).

---

## 2. Domain normalisation & the six required fields

### 2.1 Domain normalisation (§4)
Every domain accepted by the API — whether in a **request body** or a **URL path** — is normalised before validation or lookup:
1. Trim surrounding whitespace.
2. Lowercase.
3. Strip **one** trailing `.`.
4. Strip **one** leading `www.`.

The normalised domain must be a valid hostname: 2 or more labels separated by `.`, each label 1–63 characters of `[a-z0-9-]`, not starting or ending with `-`, total length ≤ 253 characters. Anything else (including URLs with a scheme or path) returns `422 validation_failed` — including on `GET /dossiers/{domain}` and `POST /dossiers/{domain}/refresh` (invalid path domain is `422`, not `404`).

Example: `Acme-Robotics.TEST.`, `www.acme-robotics.test`, and `acme-robotics.test` all name the same company and resolve to the same dossier `acme-robotics.test`. Responses always return the normalised domain.

### 2.2 The six required fields (§4 & Appendix A)

**Token definitions (A.4):**
- **Capitalised word:** one uppercase letter followed by one or more lowercase letters, of any alphabet (e.g. `Zürich`, `Müller`), with no letter or digit directly before or after it.
- **Uppercase word:** two or more uppercase letters (`AI`, `USA`), with no letter or digit directly before or after it.
- **Number:** digits optionally grouped by `,` before each group of three digits, with an optional `.` decimal part (`120`, `1,200`, `12.5`, `12,000,000`). Digits adjacent to a letter or joined by `,`/`.` in any other way are not a number.

| # | Field name | Type | Allowed value & normalisation rule (A.4 / A.5) | Example |
|---|---|---|---|---|
| 1 | `legal_name` | `string` | Registered company name written as in the excerpt (no surrounding whitespace). Format: company name or normalised domain (matched as in A.2) + 0 or more capitalised/uppercase words (each after one space) + optional `,` + one space + **case-sensitive** legal-form suffix with no letter or digit directly after it. Allowed suffixes (exact spelling/case): `Inc.`, `Corp.`, `LLC`, `LLP`, `L.P.`, `Ltd`, `Limited`, `Pty Ltd`, `plc`, `PLC`, `GmbH`, `AG`, `KG`, `SE`, `AS`, `A/S`, `ASA`, `AB`, `Oy`, `Oyj`, `B.V.`, `N.V.`, `S.A.`, `S.A.S.`, `S.L.`, `S.r.l.`, `S.p.A.`, `s.r.o.`, `a.s.`, `K.K.`. Where several matches start at the same position, the **shortest** counts. | `"Acme Robotics, Inc."` |
| 2 | `hq_city` | `string` | Headquarters city **only** (without region or country), written as in the excerpt. Place name directly after an `hq_city` statement phrase and one space: longest run of capitalised words joined by single spaces or `-` starting there, **not part of a longer such run**. | `"Lisbon"` |
| 3 | `ceo` | `string` | Full name of the chief executive, written as in the excerpt: a run of 2 or 3 capitalised words joined by single spaces, **not part of a longer such run**. Occurrences of the company name and `ceo` statement phrases are removed first **and separate the words around them** (they do not glue adjacent words together). | `"Dana Ruiz"` |
| 4 | `founded_year` | `integer` | A number of exactly four digits, from `1800` to `2099`, not part of a monetary amount. Normalised as an integer. | `2014` |
| 5 | `headcount_range` | `string` | Exactly one of 8 buckets: `1-10`, `11-50`, `51-200`, `201-500`, `501-1000`, `1001-5000`, `5001-10000`, `10001+`. Matched from any integer ≥ 1 (no decimal part) **that is not part of an amount**; preceding qualifiers such as `about` or `roughly` do not change it. Normalises to the containing bucket. A stated range (e.g. `51-200 employees`) holds two numbers; both must fall in the same bucket to support a value. | `"51-200"` |
| 6 | `funding_total` | `integer` | Total equity funding raised in **whole US dollars**. Matched case-insensitively with no letter or digit directly before or after: (`$` / `US$` / `USD` + optional space + number + optional scale: attached `k`/`m`/`mn`/`bn` or one space + `thousand`/`million`/`billion`), OR (number + optional one space + `thousand`/`million`/`billion` + one space + `dollars`/`US dollars`). Scales: `k`/`thousand` = 1,000; `m`/`mn`/`million` = 1,000,000; `bn`/`billion` = 1,000,000,000. Non-USD currencies are not amounts. Any amount that does not compute to a whole number of dollars is not a valid value. | `12000000` |

### 2.3 Per-field response shape (§4)

```json
{
  "value": "Dana Ruiz",
  "status": "known",
  "citations": [
    {
      "url": "https://acme-robotics.test/about",
      "excerpt": "Dana Ruiz has led Acme Robotics as chief executive since 2021.",
      "provider": "nimble"
    }
  ]
}
```

- `status` is `"known"` when `value` is non-null, and `"unknown"` when `value` is `null`.
- A `"known"` field must carry **one or more** citations. An `"unknown"` field must carry `"value": null` and `"citations": []`.
- Citation keys are exact: `url` (page URL served by the provider), `excerpt` (verbatim prose excerpt), `provider` (`"nimble"` or `"tavily"`).

---

## 3. Input / output flow & API UX contract

### 3.1 General conventions & authentication (§3.5, §6)
- **Media type & formats:** Requests and responses use `application/json; charset=utf-8`. Timestamps are RFC 3339 with an explicit offset (e.g. `2026-09-24T19:00:00+02:00`). IDs (`user_id`, `dossier_id`) are opaque strings of at most 64 characters. Unknown JSON body fields and unknown query parameters are ignored, never an error.
- **`POST /auth/signup`** `{ email, password, display_name }` → `201 { user_id, display_name, token }`
  - `409 email_taken` if email is already registered.
  - `422 validation_failed` if `email` is not `local@domain`, `password` is shorter than 8 characters, or `display_name` is empty or longer than 100 characters.
- **`POST /auth/login`** `{ email, password }` → `200 { user_id, display_name, token }`
  - `401 unauthenticated` on unknown email or wrong password.
  - Seeded fixture users log in immediately and retain their fixture `id` as `user_id`.
- **Bearer auth:** Every endpoint except `/health`, `/_test/*`, `/auth/signup`, and `/auth/login` requires `Authorization: Bearer <token>`. Missing, malformed, or unknown tokens return `401 unauthenticated` — checked **before** `Idempotency-Key`.
- **Shared workspace:** All authenticated users view and act on the same shared set of dossiers. Tokens do not expire; an account may hold multiple concurrent valid tokens. Passwords must be stored hashed (never plaintext).

### 3.2 End-to-end dossier lifecycle (§4, §8, §9)

```text
Authenticated caller
  ── POST /dossiers  (Idempotency-Key, { "domain": "acme-robotics.test" }) ──▶
       • Normalise & validate domain (422 validation_failed if invalid)
       • New domain: create dossier, start background build, return 202 { dossier_id, domain, state: "building" }
       • Existing domain (any state, including ready/building/failed): start NO build, return 200 { dossier_id, domain, state }

Background build (max 1 concurrent build per dossier; max 80 units budget)
  ──▶ Query providers via WebRouter (`web_router`) only (`nimble` default; `tavily` optional)
       • Exactly one successful search uses query == normalised domain (errored searches do not count)
       • Gather full-text pages (prose) and/or `nimble` research claims (asking for all 6 §4 field names)
       • Stop issuing provider calls before spending would exceed 80 units
       • Evaluate support strictly under Appendix A
       • Complete `ready` (replace fields; set `researched_at` to clock time when triggering request arrived)
         OR `failed` (only when ZERO provider calls succeeded; preserve previous fields & `researched_at`)

Caller reads & refreshes (reads make ZERO provider calls)
  ── GET /dossiers/{domain}          ──▶ 200 full dossier | 404 not_found | 422 invalid domain
  ── GET /dossiers?q=&limit=&offset= ──▶ 200 { dossiers: [...], has_more }
  ── POST /dossiers/{domain}/refresh ──▶ 202 { dossier_id, domain, state: "building" } (Idempotency-Key; body ignored)
```

### 3.3 Retrieval, listing & refresh behavior (§8)

**`GET /dossiers/{domain}`**

```json
{
  "dossier_id": "d_7",
  "domain": "acme-robotics.test",
  "state": "ready",
  "researched_at": "2026-03-01T09:00:00+00:00",
  "spent_units": 34,
  "fields": {
    "legal_name":      { "value": "Acme Robotics, Inc.", "status": "known",   "citations": [ { "url": "...", "excerpt": "...", "provider": "nimble" } ] },
    "hq_city":         { "value": "Lisbon",              "status": "known",   "citations": [ { "url": "...", "excerpt": "...", "provider": "nimble" } ] },
    "ceo":             { "value": null,                  "status": "unknown", "citations": [] },
    "founded_year":    { "value": 2014,                  "status": "known",   "citations": [ { "url": "...", "excerpt": "...", "provider": "nimble" } ] },
    "headcount_range": { "value": "51-200",              "status": "known",   "citations": [ { "url": "...", "excerpt": "...", "provider": "nimble" } ] },
    "funding_total":   { "value": 12000000,              "status": "known",   "citations": [ { "url": "...", "excerpt": "...", "provider": "nimble" } ] }
  }
}
```

- `state`: `"building"` while a build runs; otherwise `"ready"` or `"failed"` (outcome of latest build).
- `fields`: always contains all six keys. Before the first `ready` build completes (including after a failed first build), all six fields are `"unknown"` and `researched_at` is `null`. While a later refresh runs, or after a later build fails, `fields` and `researched_at` continue to reflect the last `ready` build.
- `researched_at`: clock time when the request that started the last `ready` build was received, or `null`.
- `spent_units`: cumulative cost across **every** build of this dossier since creation. (Per-call provider unit pricing is documented in Issue #3.)
- Domain in path is normalised (§2.1): invalid domain → `422 validation_failed`; valid domain with no dossier → `404 not_found`.

**`GET /dossiers?q=acme&limit=50&offset=0`**

```json
{
  "dossiers": [
    {
      "dossier_id": "d_7",
      "domain": "acme-robotics.test",
      "state": "ready",
      "legal_name": "Acme Robotics, Inc.",
      "researched_at": "2026-03-01T09:00:00+00:00",
      "spent_units": 34
    }
  ],
  "has_more": false
}
```

- `legal_name` is the `legal_name` field's string value or `null`.
- `q` is optional: case-insensitive substring match against `domain` or `legal_name`; empty `q` returns all dossiers.
- Ordered by `domain` ascending.
- `limit` defaults to `50` (`1..200`); `offset` defaults to `0` (`>= 0`). Integer query parameters must be plain decimal digits (`1e9`, `4.0`, `+4` → `422 validation_failed`).
- `has_more` is `true` when items exist beyond the last returned item.

**`POST /dossiers/{domain}/refresh`**
- Requires `Idempotency-Key`. Takes no body (any supplied body is ignored and excluded from replay comparison).
- Invalid path domain → `422 validation_failed`; unknown dossier → `404 not_found`.
- Always triggers a fresh research build (even if nothing changed, and required to retry a `failed` dossier since `POST /dossiers` will not rebuild an existing dossier), adding its cost to `spent_units`.
- If a build is already running for that dossier, starts **no** second build and returns `202 { dossier_id, domain, state: "building" }`.

### 3.4 Timing, concurrency & state UX (§2, §3.3–§3.4, §8, §10, §11)
- **Completion bounds:** Against fast/mock providers (each call ≤ 1 s), a build finishes within **10 s**. Against live providers, a build must allow for slow search/research calls rather than aborting prematurely, and still finish `ready` or `failed` within **300 s**. (Provider-specific call timeout rules belong to Issue #3.)
- **Concurrency & linearizability:** Concurrent `POST /dossiers` requests for the same normalised domain create one dossier and start one build regardless of key. Overall concurrent reads and writes must behave as if executed serially, with all invariants holding at every read.
- **Clock & state lifecycle:** All timestamps come from the service clock (standing still between `/_test/clock` calls). Disk is ephemeral; state need not survive abrupt container restarts. Atomic state transfer is supported via `/_test/export` and `/_test/import` (making zero provider calls; an export taken while a build runs snapshots the prior completed state, or `failed` with all `unknown` fields if none completed). A build running during `/_test/reset` must not affect post-reset state. *(Test-control verification is owned by Issue #2.)*

### 3.5 Idempotency & error contract (§5 & §7)
- `Idempotency-Key` is required independently on `POST /dossiers` and `POST /dossiers/{domain}/refresh`, scoped to **the authenticated user**:
  - Header absent or empty → `400 missing_idempotency_key`.
  - Length > 255 characters → `422 validation_failed`.
  - **Replay** (same user, same method, **same raw path**, **same parsed body** ignoring key order/whitespace/unknown fields; refresh ignores any body) → **`200`** with the original JSON body, even if the dossier later changed; starts no build and makes no provider call.
  - **Different path with the same key** (e.g. `POST /dossiers` vs `/refresh`, or two different domain paths including casing differences like `Acme-Robotics.test` vs `acme-robotics.test` in `/refresh`) → treated as a **different request** and succeeds normally (neither a replay nor a `409`).
  - **Same path with a different body** (including domain casing differences in `POST /dossiers`, e.g. `Acme-Robotics.test` vs `acme-robotics.test`) → **`409 idempotency_key_reuse`**. Resolved after authentication and JSON object parsing, **before** field validation.
  - **Concurrent identical requests with an unused key:** **exactly one** returns the normal response (`202` or `200`); all others return **`200`** with the same body; the operation takes effect only once.
  - **Prior `4xx` failure:** key is not consumed and remains reusable as a first use.
- **Standard error shape:** `{ "error": { "code": "...", "message": "..." } }`:
  - `400 malformed_request` — unparseable JSON body, or a field of the **wrong JSON type**.
  - `400 missing_idempotency_key` — required `Idempotency-Key` absent or empty.
  - `401 unauthenticated` — missing/invalid bearer token, or wrong login credentials.
  - `404 not_found` — no such resource (valid normalised domain with no dossier).
  - `409 idempotency_key_reuse` — claimed key reused on same path with different body.
  - `409 email_taken` — signup email already registered.
  - `422 validation_failed` — missing required field/query param, or right JSON type with invalid format/out-of-range value (when no more specific code applies).
  - **Zero `5xx` tolerance:** requests must never produce `5xx`, including under concurrent load or provider errors.

---

## 4. Evidence & support rules (Appendix A)

### 4.1 Evidence quality, reliability & prose boundaries (§4, A.1)
- **Verbatim prose only:** Every citation excerpt is copied **character-for-character** from the served page's **prose** (runs of whitespace may collapse to a single space), **1 to 500 characters** long.
- **Header exclusion:** A page text may begin with header lines (`Name: value`, where `Name` is a capitalised word or several joined by `-`), ending at the first empty line; everything after is **prose** (if the first line is not a header line, all text is prose). Header lines — including `Facts:` JSON — and page titles are **informative only** and must never be cited.
- **Single-sentence segmentation (A.1):** Prose is split into lines at each line break, and each line into sentences after `.`, `!`, or `?` (including any immediately following `"`, `”`, `’`, or `)`) when whitespace follows. A `.` ending an A.4 legal-form suffix written as a whole word does **not** end a sentence. Surrounding whitespace is trimmed and empty sentences dropped. An excerpt is a **single sentence** when, after collapsing whitespace runs to one space, this rule yields exactly one sentence.
- **Precision & completeness (§1, §4, §8):** No value may be guessed or inferred without an Appendix A supporting citation. Conversely, when a build completes `ready`, every field supported by the company's evidence (pages returned by company-naming searches plus `nimble` research claims, within the 80-unit budget) must be returned as `known`.

### 4.2 Five necessary & sufficient conditions for support (A.2)
An excerpt supports value `V` for field `F` of a company **if and only if** all five hold:
1. It is a **single sentence** (A.1).
2. It **names the company**: contains the normalised domain or derived company name (first domain label with each `-` replaced by a space, e.g. `acme-robotics.test` → `Acme Robotics`), matched case-insensitively as whole words (characters before/after are not letters or digits).
3. It contains at least one **statement phrase for `F`** (A.3), matched case-insensitively as whole words (spaces in phrases match one space).
4. It contains **none of the 17 negating phrases** (A.3), matched case-insensitively as whole words: `in talks to`, `plans to`, `planning to`, `wants to`, `expects to`, `hopes to`, `aims to`, `seeking`, `could`, `would`, `might`, `reportedly`, `rumoured`, `former`, `formerly`, `will become`, `not`.
5. It contains **at least one** value in `F`'s format (A.4), and **every** value in `F`'s format in that sentence normalises to `V` (A.5).

### 4.3 Field-by-field evidence guide (A.3)

| Field | Statement phrases (any one) | Valid supporting example (`acme-robotics.test`) | Rejected example |
|---|---|---|---|
| `legal_name` | `legal name`, `registered name`, `registered as`, `registered company`, `legal entity`, `name of record` | `The legal name of Acme Robotics is Acme Robotics, Inc.` → `"Acme Robotics, Inc."` | Brand name without a statement phrase or without an exact case-matched A.4 legal suffix |
| `hq_city` | `headquartered in`, `headquarters in`, `head office in`, `based in`, `registered office in`, `registered seat in` | `Acme Robotics is headquartered in Lisbon, Portugal.` → `"Lisbon"` | `Acme Robotics opened a sales office in Porto.` (no `hq_city` statement phrase) |
| `ceo` | `chief executive officer`, `chief executive`, `CEO` | `Dana Ruiz has led Acme Robotics as chief executive since 2021.` → `"Dana Ruiz"` | `Acme Robotics former CEO Dana Ruiz spoke.` (negating phrase `former`) |
| `founded_year` | `founded`, `founding`, `established`, `incorporated` | `Acme Robotics was founded in 2014.` → `2014` | `© 2014 Acme Robotics.` (no `founded_year` statement phrase) |
| `headcount_range` | `employs`, `employees`, `staff`, `people`, `headcount`, `workforce` | `Acme Robotics employs about 120 people.` → `"51-200"` | `Acme Robotics has 40-60 employees.` (numbers map to two different buckets) |
| `funding_total` | `raised`, `funding`, `invested`, `investment` | `Acme Robotics has raised $12M.` → `12000000` | `Acme Robotics is reportedly in talks to raise $40M.` (negating phrases) |

### 4.4 Missing, partial, conflicting evidence & research claims (§4 & §8)
- **Unknown / missing field:** return `{ "value": null, "status": "unknown", "citations": [] }`. Never fabricate or keep unsupported claims.
- **Partial dossier:** as long as at least one provider call succeeded, the build completes **`ready`** even when some or all fields are `unknown`. Only when **zero** provider calls succeeded does the build end as **`failed`** (retaining any prior `ready` fields).
- **Conflicting sources:** when evidence supports multiple distinct values for the same field, pick **one** supported value and attach **only** citations supporting that chosen value (never mix conflicting citations).
- **Nimble research claims:** a research answer pairs a claimed value with a citation; assert the claim **only** if that citation supports it under Appendix A. If unsupported and no other evidence supports the field, the field must remain `unknown`.

---

## 5. Product risks & open questions

No product-level specification blockers remain; all ambiguities from early drafts are resolved by `stage-1.md`. The following **product risks** and **cross-team alignment points** should be tracked:

| # | Risk / Alignment Item | Impact | Mitigation / Owner |
|---|---|---|---|
| R1 | **Strict Appendix A false negatives & multi-number interference:** Valid prose missing an exact statement phrase, spanning two sentences, containing `not`/`former` anywhere in the sentence, or combining two numbers in one sentence (e.g. `Founded in 2014, Acme Robotics employs 120 people.` contains two headcount-format integers in different buckets) cannot support the affected field. | Legitimate fields may return `unknown` despite human-readable evidence. | Follow Appendix A strictly; prefer `unknown` over unsupported assertions; gather additional clean sentences within the 80-unit budget. |
| R2 | **80-unit cap vs. coverage on hard domains:** Costly provider calls or slow live responses can exhaust the 80-unit cap or 300 s window before all six fields are verified. | Lower field recall on complex domains. | Enforce hard stop before exceeding 80 units and complete `ready` with gathered evidence. *(Provider strategy & cost model owned by Issue #3.)* |
| R3 | **No tie-breaker for conflicting supported values:** Spec permits selecting any one supported value when sources conflict (no recency/authority rule). | Valid runs may pick different values for the same domain. | Always attach only citations supporting the chosen value; never blend citations across conflicting values. |
| R4 | **Non-USD funding & fractional USD ignored:** EUR/GBP amounts or amounts not yielding whole US dollars (e.g. `$1.2345k`) are invalid under A.4/A.5. | Non-US companies may show `funding_total: unknown`. | Do not convert currencies or round fractional dollars; adhere strictly to A.4/A.5. |
| R5 | **CEO format edge cases:** Names >3 words, mononyms, lowercase particles (e.g. `van der Berg`), or a sentence-initial capitalised word directly preceding a name (`Today Dana Ruiz...`) can fail or distort A.4's 2–3 capitalised-word rule. | Potential `ceo: unknown` or mis-parsed candidate if A.4 boundaries are not checked carefully. | Implement A.4 boundary rules verbatim (including separating words around removed company name / CEO phrases). |
| R6 | **Idempotency path vs. body casing:** `Acme-Robotics.test` and `acme-robotics.test` refer to one dossier, yet reusing the same `Idempotency-Key` succeeds as a separate request when casing differs in the `/refresh` **path**, while returning `409 idempotency_key_reuse` when casing differs in the `POST /dossiers` **body**. | Subtle idempotency failures if domain normalisation runs before idempotency keying. | Key idempotency on raw path and parsed body (ignoring unknown fields) **before** domain normalisation. |
| R7 | **Failed-first-build UX & ephemeral state:** Re-calling `POST /dossiers` on a `failed` dossier returns `200` without rebuilding (caller must call `/refresh`), and Stage 1 has no UI or crash persistence. | Callers/reviewers may expect `POST /dossiers` to retry or state to survive abrupt restarts. | Document `/refresh` retry flow clearly; rely on `/_test/export` & `/_test/import` for snapshot transfer (Issue #2). UI remains deferred to Stage 2. |
| Q1 | **Alignment with Issue #2 (Larry D. Ross) `[OPEN — coordination]`:** Confirm QA plan covers invalid path domain `422` vs `404`, `400 malformed_request` vs `422 validation_failed`, idempotency path/body casing & concurrency (`202` + `200`), failed-first-build `/refresh` retry, and `/_test/*` snapshot/clock semantics. | Prevents spec-edge verification gaps before submission. | Coordinate with Larry D. Ross on Issue #2. |
| Q2 | **Alignment with Issue #3 (Raghvendra Dubey) `[OPEN — coordination]`:** Confirm Nimble/WebRouter research covers the single exact-domain search invariant (§4), `nimble` research output schema using exact §4 field names (§9), and stopping before exceeding 80 units while meeting fast (10 s) and live (300 s) completion bounds. | Ensures provider integration satisfies §4, §8, and §9 invariants. | Coordinate with Raghvendra Dubey on Issue #3. |

---

## 6. Issue #1 acceptance criteria checklist

- [x] All six required fields reviewed (`legal_name`, `hq_city`, `ceo`, `founded_year`, `headcount_range`, `funding_total`).
- [x] Input/output flow documented (domain normalisation, auth, create, background build, retrieve, list, refresh, timing, idempotency, errors).
- [x] Evidence requirements summarized (source URLs, verbatim prose excerpts, provider tag, quality & reliability, Appendix A rules, missing/partial/conflicting & research claim handling).
- [x] Unknown-field and partial-response handling documented.
- [x] Product risks and cross-team alignment questions listed.
- [x] UI implementation deferred until Stage 2.
- [x] Deliverable placed at `docs/stage-1/product-requirements.md` on branch `docs/stage-1-product-requirements` via PR #5 (no implementation code, no official spec edits).
