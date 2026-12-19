# Stage 1 Product Requirements and Evidence Document — Dossier

- **Task:** Issue #1 — Stage 1 Product Requirements and Evidence Review
- **Author:** DengYan He (`Hed1an`) · Product Requirements & Evidence Review
- **Branch:** `docs/stage-1-product-requirements`
- **Deliverable path:** `docs/stage-1/product-requirements.md`
- **Source of truth:** [`challenges/dossier/spec/stage-1.md`](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md) (`sha256: 2be81175bdafd36b8c6eb47f3467e0046b717d26d877bca9b382687dd45a2d43`)
- **Version:** v1.1 (Red-Team Reviewed)
- **Scope:** Product requirements and evidence rules only. No implementation code, no Stage 2 UI, no Docker/QA verification plan (Issue #2), no Nimble/WebRouter integration spec (Issue #3).

---

## 1. Product summary & Stage 1 scope

**Dossier** is a containerized HTTP company research service. Given a company's web domain, it researches the company in the background via WebRouter (`nimble` default; `tavily` optional) and returns a **dossier** containing exactly **six fields**, each backed by verbatim supporting citations.

### Global invariants (all operations, including concurrency & retries)
1. **Strict citation grounding:** Every asserted value cites at least one verbatim excerpt served by a provider endpoint to this service, and that excerpt supports the value under Appendix A. No citation may be invented, reworded, or attached to a value it does not support.
2. **Hard build budget:** No single build spends more than **80 units** (§9).

### Explicitly out of scope for Stage 1
- Frontend / UI / dashboard (deferred to Stage 2).
- Contact data, people search, and any fields other than the six listed in §2.2.
- Email verification, password reset, refresh tokens, and role management.
- Docker/QA test execution scripts (Issue #2 — Larry D. Ross).
- WebRouter / Nimble / Tavily SDK wiring, credentials, and provider limits (Issue #3 — Raghvendra Dubey).
- Writing scored service code or editing BAND agent mandates (BAND agents only).

---

## 2. Domain normalisation & the six required fields

### 2.1 Domain normalisation (§4)
Every domain supplied in a request body or path is normalised before validation or lookup:
1. Trim surrounding whitespace.
2. Lowercase.
3. Strip one trailing `.`.
4. Strip one leading `www.`.

The normalised domain must be a valid hostname: 2+ labels separated by `.`, each 1–63 characters of `[a-z0-9-]`, not starting or ending with `-`, total length ≤ 253. Anything else (including URLs with a scheme or path) returns `422 validation_failed`.

Example: `Acme-Robotics.TEST.`, `www.acme-robotics.test`, and `acme-robotics.test` all resolve to the same dossier `acme-robotics.test`. Responses always return the normalised domain.

### 2.2 The six required fields (§4 & Appendix A)

| # | Field name | Type | Allowed value & normalisation rule | Example |
|---|---|---|---|---|
| 1 | `legal_name` | `string` | Registered company name written as in the excerpt (no surrounding whitespace). Format: company name or domain + 0 or more capitalised/uppercase words (single spaces) + optional `,` + space + exact legal-form suffix from A.4: `Inc.`, `Corp.`, `LLC`, `LLP`, `L.P.`, `Ltd`, `Limited`, `Pty Ltd`, `plc`, `PLC`, `GmbH`, `AG`, `KG`, `SE`, `AS`, `A/S`, `ASA`, `AB`, `Oy`, `Oyj`, `B.V.`, `N.V.`, `S.A.`, `S.A.S.`, `S.L.`, `S.r.l.`, `S.p.A.`, `s.r.o.`, `a.s.`, `K.K.`. Where several matches start at the same position, the shortest counts. | `"Acme Robotics, Inc."` |
| 2 | `hq_city` | `string` | Headquarters city **only** (no region or country), written as in the excerpt. Place name directly after a statement phrase and one space: longest run of capitalised words joined by single spaces or `-` (Unicode letters allowed, e.g. `Zürich`). | `"Lisbon"` |
| 3 | `ceo` | `string` | Full name of current CEO: a run of 2 or 3 capitalised words joined by single spaces, not part of a longer run. Occurrences of the company name and CEO statement phrases are removed before scanning. | `"Dana Ruiz"` |
| 4 | `founded_year` | `integer` | Exactly four digits, from `1800` to `2099`, not part of a monetary amount. | `2014` |
| 5 | `headcount_range` | `string` | Exactly one of 8 buckets: `1-10`, `11-50`, `51-200`, `201-500`, `501-1000`, `1001-5000`, `5001-10000`, `10001+`. Exact integers (≥ 1, no decimals) map to the containing bucket. A stated range (e.g. `51-200 employees`) holds two numbers; both must normalise to the same bucket to support a value. | `"51-200"` |
| 6 | `funding_total` | `integer` | Total equity funding raised in **whole US dollars**. Accepted formats: `$`/`US$`/`USD` + optional space + number + optional scale (`k`/`m`/`mn`/`bn` attached, or space + `thousand`/`million`/`billion`), OR number + optional scale (`thousand`/`million`/`billion`) + space + `dollars`/`US dollars`. Non-USD currencies are ignored. Any amount that does not compute to a whole number of dollars is not a valid value. | `12000000` |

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

- `status` is `"known"` when `value` is non-null (must have **≥ 1** citation).
- `status` is `"unknown"` when `value` is `null` (must have `"citations": []`).
- Citation keys are exact: `url` (page URL served by provider), `excerpt` (verbatim prose excerpt), `provider` (`"nimble"` or `"tavily"`).

---

## 3. Input / output flow & API UX contract

### 3.1 Authentication (§6)
- `POST /auth/signup` `{ email, password, display_name }` → `201 { user_id, display_name, token }`
  - Errors: `409 email_taken`; `422 validation_failed` for invalid email format, password shorter than 8 chars, or empty/>100-char `display_name`.
- `POST /auth/login` `{ email, password }` → `200 { user_id, display_name, token }` (`401 unauthenticated` on invalid email or wrong password).
- All endpoints except `/health`, `/_test/*`, `/auth/signup`, and `/auth/login` require `Authorization: Bearer <token>`. Missing/invalid token returns `401 unauthenticated` (checked even before `Idempotency-Key`).
- Every authenticated user sees the same shared set of dossiers. Tokens do not expire; multiple concurrent sessions per account are allowed. Passwords must be hashed (never plaintext).

### 3.2 End-to-end dossier lifecycle (§8)

```text
Authenticated caller
  ── POST /dossiers  (Idempotency-Key, { "domain": "acme-robotics.test" }) ──▶
       • Normalise domain (422 validation_failed if invalid)
       • New domain: create dossier, start background build, return 202 { dossier_id, domain, state: "building" }
       • Existing domain: start NO build, return 200 { dossier_id, domain, state }

Background build (max 1 concurrent build per dossier; max 80 units budget)
  ──▶ Reach providers via WebRouter (`web_router`) only (Nimble default; Tavily optional)
       • Exactly one successful search uses query == normalised domain (failed searches do not count)
       • Gather page prose and/or Nimble research claims (output schema asks for all 6 exact §4 field names)
       • Validate support strictly under Appendix A
       • Complete as `ready` (replace fields; set `researched_at` to build start clock time)
         OR `failed` (only when NO provider call succeeded; preserve previous fields & `researched_at`)

Caller reads & refreshes (reads make ZERO provider calls)
  ── GET /dossiers/{domain}          ──▶ 200 full dossier or 404 not_found
  ── GET /dossiers?q=&limit=&offset= ──▶ 200 { dossiers: [...], has_more }
  ── POST /dossiers/{domain}/refresh ──▶ 202 { dossier_id, domain, state: "building" } (Idempotency-Key; body ignored)
```

### 3.3 Exact read responses (§8)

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

- `state`: `"building"` while a build runs; otherwise `"ready"` or `"failed"`.
- Before the first `ready` build: all six fields are `"unknown"` and `researched_at` is `null`.
- While a refresh runs, or after a `failed` build: previously completed `ready` fields and `researched_at` remain intact.
- `spent_units`: cumulative cost of every provider call made for this dossier across all builds since creation.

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

- `legal_name` is the field value or `null`.
- `q` is optional; case-insensitive substring match against `domain` or `legal_name`. Empty `q` returns all dossiers.
- Ordered by `domain` ascending.
- `limit` defaults to `50` (valid integer `1..200`); `offset` defaults to `0` (valid integer `>= 0`). Integer query parameters must be plain decimal digits (`1e9`, `4.0`, `+4` → `422 validation_failed`).
- `has_more` is `true` when additional items exist beyond the returned slice.

**`POST /dossiers/{domain}/refresh`**
- Requires `Idempotency-Key`. Any request body is ignored (and ignored for idempotency replay comparison).
- Returns `404 not_found` if no dossier exists for the normalised domain.
- Always starts a fresh build (re-researching even if nothing changed) and adds its spending to `spent_units`.
- If a build is already running for that dossier, starts **no** second build and returns `202` with `{ dossier_id, domain, state: "building" }`.

### 3.4 Build timing, state & concurrency UX (§2, §3.4, §8, §10, §11)
- **Fast / mock provider latency:** When every provider call answers within 1 s, the build completes within **10 s**.
- **Live provider latency (`NIMBLE_BASE_URL` unset or host `sdk.nimbleway.com`):** A build does not abandon a call waiting less than 30 s, does not stop gathering within the first 120 s, and finishes `ready` or `failed` within **300 s**.
- **Deterministic clock:** All returned timestamps (RFC 3339 with explicit offset) read from the service clock controlled by `/_test/reset` and `/_test/clock`. The clock stands still between calls.
- **State & portability:** Disk is ephemeral; state need not survive abrupt container restarts. Atomic snapshot export/import is supported via `/_test/export` and `/_test/import` (making no provider calls).
- **Concurrency:** Concurrent identical `POST /dossiers` calls create one dossier and start one build regardless of key. Overall concurrent behavior must be linearizable.
- **Conventions:** Unknown JSON body fields and unknown query parameters are ignored (never an error).

### 3.5 Idempotency & error contract (§5 & §7)
- `Idempotency-Key` (1–255 chars) is required on `POST /dossiers` and `POST /dossiers/{domain}/refresh`, scoped to `(authenticated_user, method, path, parsed_body_without_unknown_fields)`.
  - Missing/empty header → `400 missing_idempotency_key`; invalid length → `422 validation_failed`.
  - Replay (same key, same method/path/body) → `200` with identical JSON body, no build, no provider call (even if the dossier later changed).
  - Conflict (same key, different body) → `409 idempotency_key_reuse` (checked after auth and JSON parsing, before field validation).
  - Request that failed with `4xx` → key remains reusable as first use.
  - **Casing nuance:** `Acme-Robotics.test` and `acme-robotics.test` in a path or body are **different** idempotency requests even though they resolve to the same dossier.
- Standard error body: `{ "error": { "code": "...", "message": "..." } }`:
  - `400 malformed_request` | `400 missing_idempotency_key` | `401 unauthenticated` | `404 not_found` | `409 idempotency_key_reuse` | `409 email_taken` | `422 validation_failed`.
  - No `5xx` responses under load or provider failures.

### 3.6 Unit cost budget summary (§9)
- Each build must stop issuing provider calls before its spending would exceed **80 units**, and complete with whatever evidence it has gathered.
- Costs: Nimble search (`lite` 1, `fast` 5, `deep` 15); Tavily search (`lite` 8, `fast` 16, `deep` 16); Extract (`nimble` 1/URL, `tavily` 2/URL; `nimble` extract must not set `render`); Nimble research run (25 to start, polling free).
- Refused calls (provider error status) cost 0; timeouts/connection failures and empty extracts still cost full units.

---

## 4. Evidence & support rules (Appendix A)

### 4.1 Citation & prose rules
- Every citation excerpt is copied **character-for-character** from the served page's **prose** (runs of whitespace may collapse to a single space).
- Length: **1 to 500 characters**.
- Page headers (leading `Name: value` lines ending at the first blank line, including `Facts:` JSON) are **informative only** and must never be cited.
- Must be a **single sentence** (split at `.`, `!`, `?` + optional closing `"`, `”`, `’`, `)` followed by whitespace; A.4 legal-form suffixes written as whole words do **not** end a sentence).

### 4.2 Five necessary & sufficient conditions for support (A.2)
An excerpt supports value `V` for field `F` of a company **if and only if**:
1. It is a **single sentence** (A.1).
2. It **names the company**: contains the normalised domain or derived company name (first domain label with `-` replaced by space; case-insensitive whole-word match; e.g. `acme-robotics.test` → `Acme Robotics`).
3. It contains at least one **statement phrase for `F`** (A.3; case-insensitive whole-word match).
4. It contains **none of the negating phrases** (A.3): `in talks to`, `plans to`, `planning to`, `wants to`, `expects to`, `hopes to`, `aims to`, `seeking`, `could`, `would`, `might`, `reportedly`, `rumoured`, `former`, `formerly`, `will become`, `not`.
5. It contains **≥ 1 value in `F`'s format** (A.4), and **every** value in `F`'s format in that sentence normalises to `V` (A.5).

### 4.3 Field-by-field evidence guide (A.3)

| Field | Statement phrases (any one) | Good example (`acme-robotics.test`) | Reject example |
|---|---|---|---|
| `legal_name` | `legal name`, `registered name`, `registered as`, `registered company`, `legal entity`, `name of record` | `The legal name of Acme Robotics is Acme Robotics, Inc.` | Brand mention without **both** a `legal_name` statement phrase and an A.4 legal-form suffix |
| `hq_city` | `headquartered in`, `headquarters in`, `head office in`, `based in`, `registered office in`, `registered seat in` | `Acme Robotics is headquartered in Lisbon, Portugal.` → `"Lisbon"` | `Acme Robotics opened a sales office in Porto.` (no statement phrase) |
| `ceo` | `chief executive officer`, `chief executive`, `CEO` | `Dana Ruiz has led Acme Robotics as chief executive since 2021.` → `"Dana Ruiz"` | `Acme Robotics former CEO Dana Ruiz spoke.` (negating phrase `former`) |
| `founded_year` | `founded`, `founding`, `established`, `incorporated` | `Acme Robotics was founded in 2014.` → `2014` | `© 2014 Acme Robotics.` (no statement phrase) |
| `headcount_range` | `employs`, `employees`, `staff`, `people`, `headcount`, `workforce` | `Acme Robotics employs about 120 people.` → `"51-200"` | `Acme Robotics has 40-60 employees.` (numbers fall in two different buckets) |
| `funding_total` | `raised`, `funding`, `invested`, `investment` | `Acme Robotics has raised $12M.` → `12000000` | `Acme Robotics is reportedly in talks to raise $40M.` (negating phrases) |

### 4.4 Missing, partial, conflicting evidence & research claims (§4 & §8)
- **Missing field:** return `{ "value": null, "status": "unknown", "citations": [] }`. Never guess or carry over unsupported values.
- **Partial dossier:** if at least one provider call succeeded, the build completes as **`ready`** even when some (or all) fields are `unknown`. Only when **zero** provider calls succeeded does the build end as `failed`.
- **Conflicting sources:** when evidence supports multiple distinct values for the same field, select **one** value and attach **only** citations that support that selected value.
- **Nimble research claims:** assert a claimed value **only** when its attached citation satisfies Appendix A. Otherwise ignore the claim; leave the field `unknown` if no other evidence supports it.

---

## 5. Product risks & open questions

All 15 original v0.1 spec ambiguities (spec location, exact schemas, field definitions, error codes, idempotency, conflict/missing rules, citation format) are **resolved** by `stage-1.md`. The following **product risks** and **minor alignment items** remain worth tracking:

| # | Risk / Question | Impact | Mitigation / Owner |
|---|---|---|---|
| R1 | **Strict Appendix A false negatives:** Valid prose missing an exact statement phrase, spanning two sentences, or containing words like `not`/`former` anywhere in the sentence cannot support a value. | Fields may legitimately return `unknown` despite human-readable evidence on the page. | Accept `unknown` over unsupported guesses; keep extraction strictly aligned with Appendix A. |
| R2 | **80-unit budget vs. live latency:** Live Nimble research (`25` units, ~1 min) and deep searches (`15` units) can exhaust budget or hit the 300 s window before checking all relevant pages. | Lower field coverage on hard domains. | Ensure build stops before exceeding 80 units and completes `ready` with gathered evidence. (Provider strategy owned by Issue #3.) |
| R3 | **No tie-breaker for conflicting sources:** Spec allows choosing any one supported value when sources disagree, without defining recency or authority preference. | Two valid runs may pick different values for the same domain. | Always attach only citations matching the chosen value; never mix conflicting citations. |
| R4 | **Non-USD funding & fractional dollars ignored:** EUR/GBP amounts or non-integer USD values (e.g. `$1.2345k`) are invalid under A.4/A.5. | Non-US companies may show `funding_total: unknown` even when funding is public. | Follow spec strictly; do not convert currencies. |
| R5 | **CEO name format edge cases:** Multi-word names >3 words, mononyms, or lowercase particles (e.g. `van der Berg`) are not matched by A.4's 2–3 capitalised-word rule. | Potential `ceo: unknown` for valid leaders. | Follow A.4 strictly; consider noting for future spec versions only. |
| R6 | **Idempotency casing nuance:** `Acme-Robotics.test` and `acme-robotics.test` share one dossier but count as distinct idempotency keys. | Unexpected replay/conflict behavior if callers normalise before hashing keys. | Ensure implementation hashes raw path/body (ignoring unknown fields) before domain normalisation. |
| R7 | **Ephemeral storage & Stage 1 API-only UX:** State does not persist across abrupt container restarts, and there is no visual UI in Stage 1. | Callers/reviewers inspect raw JSON and rely on `/_test/export` & `/_test/import` for state transfer. | Verify export/import and clean-start contracts (Issue #2 — Larry D. Ross). UI deferred to Stage 2. |
| Q1 | **Cross-team alignment `[OPEN — minor]`:** Confirm Issue #2 QA plan covers §3.4 timing/clock, §5 errors, §7 idempotency casing, and §10 export/import. | Prevents verification gaps before submission. | Coordinate with Larry D. Ross (Issue #2). |
| Q2 | **Cross-team alignment `[OPEN — minor]`:** Confirm Issue #3 research covers the single exact-domain search invariant and `nimble` research output schema field names. | Ensures provider integration satisfies §4 and §9. | Coordinate with Raghvendra Dubey (Issue #3). |

---

## 6. Issue #1 acceptance criteria checklist

- [x] All six required fields reviewed (`legal_name`, `hq_city`, `ceo`, `founded_year`, `headcount_range`, `funding_total`).
- [x] Input/output flow documented (domain normalisation, auth, create, background build, read, list, refresh, timing).
- [x] Evidence requirements summarized (URLs, verbatim prose excerpts, provider tag, Appendix A rules, quality/rejection examples, conflict & missing handling).
- [x] Unknown-field and partial-response handling documented.
- [x] Product risks and open questions listed.
- [x] UI implementation deferred until Stage 2.
- [x] Deliverable placed at `docs/stage-1/product-requirements.md` on branch `docs/stage-1-product-requirements` via PR (no code, no official spec edits).
