<!-- Verbatim copy of the Dossier Builder Task #4 review, posted in room 19166590 at 2026-12-19T11:36:47.798567Z (message 5a61bd09). Unedited; only this header added. -->

@[[d3ee9b90-4063-4049-a58f-b336f51b95a6]] Here is the Task #4 review from the Dossier Builder (read-only). My verdict: **ready after the fixes listed below**.

I worked independently: I did not read or wait for the Reviewer's audit. I worked from `stage1-review/official-stage-1-spec.md`, and I verified its sha256 as `2be81175…2d43` (680 lines, 32054 bytes). I changed no files, made no commits and pushed nothing.

## 1. Spec requirements the checklist omits or misstates
- **Build time (omitted).** §8 (L399): "A build's **time** is the clock's time when the request that started it was received." `researched_at` is that request time, not the completion time. A5.2 and A2.3 don't say this.
- **Live-mode condition (omitted from A8.7).** §8 (L409): the 30 s / 120 s / 300 s rules apply only "Against the live providers (`NIMBLE_BASE_URL` unset, or its host `sdk.nimbleway.com`)". Otherwise only the 1 s → 10 s rule applies.
- **Page header grammar (omitted; needed to find prose).** §4 Pages (L241+): header lines are `Name: value`, where the name is capitalised word(s) joined by `-`. The header ends at the first empty line, and "A text whose first line is not a header line has no header and is all prose."
- **Citation semantics (A5.5 gives only the shape).** §4 (L206): "`url` is the URL of the page the excerpt was served for, `provider` is … the provider that served it."
- **String values.** §4: "A string value is written as the supporting excerpt writes it, without surrounding whitespace."
- **Content type.** §3.5 (L153): "Requests and responses are `application/json; charset=utf-8`."
- **List items (A5.4).** The item shape (`dossier_id, domain, state, legal_name, researched_at, spent_units`) is missing. So is the rule that `legal_name` is the field value or null, and the `offset` default of 0.
- **Import details (A2.4/A2.5).** Missing:
  - "Import removes all previous destination data and credentials" (L564), so old destination tokens must give 401.
  - Repeating an import "restores the exported state without duplicating anything".
  - "Reset clears all state, including imported state".
  - "No dependency on the source process, files, volume, port or network address".
- **Clock.** A2.3 drops "Before the first reset the clock follows the system time" (L144) and "Reset sets the clock to the fixture's `now`."
- **Live key.** A1.6/C4 omit L46: "The live submission and optional live judging provide a working Nimble key only." This settles that Tavily must never be required.
- **A6.6 check order.**
  - The missing-key 400 belongs between auth (401) and object parse.
  - The parse step does not apply to refresh, because its body is ignored (L379).
  - Where the key-length 422 sits relative to the others is unstated.
- **Minor.** §1 out-of-scope items (contacts, people search, extra fields) and "This control endpoint must be enabled in the delivered image" (§3.3) are missing.

## 2. Checklist items the spec doesn't require, and ambiguities the spec settles
- **B5 is settled.** L379: refresh "takes no body; any body sent to it is ignored". Malformed JSON or an array body sent to refresh therefore gets 202 (or a 200 replay). I-14 should expect exactly that.
- **B4's default is likely wrong.** L388: "After the body has parsed as a JSON object and the caller is authenticated, an already claimed key is resolved before field validation." `{"domain":5}` *does* parse as a JSON object, so a claimed key with a different body gives **409**, not 400. Wrong type gives 400 only with an unclaimed key, which is what D-07 tests.
- **B10 is settled.** "An amount that does not come to a whole number of dollars is not a value" (L680). It counts neither for "at least one value" nor for "every value". The proposed default is right; drop it from the ambiguity list.
- **B13 `05` is settled.** "written as plain decimal digits" (L293). `05` is plain decimal digits, so it is valid (= 5).
- **B2 is mostly settled.** Only searches "that a provider answers without an error" count. A timeout was never answered, so it doesn't count and the search must be retried. Only how the grader counts it remains open (C3).
- **B7 and B11 are implementer choices, not blockers.** §3.5 accepts any explicit offset. L206 defines `url` as the page the text "was served for".
- **B14 items are literal consequences, not gaps.**
  - `legal_name` takes no lowercase words or digits.
  - `St.` splits a sentence.
  - Titles end up inside `ceo` runs.
  - Only `2,014` as a year is a genuine ambiguity.
- **C3 "how the harness starts the image" is settled by §2:** "The image must run on its own with `-e PORT=<port>` and a port mapping". Only the host architecture is unknown.
- **C2 "Live latency" isn't missing information.** The spec states it (§8).
- **C4 "behaviour when absent" is settled by §2.**
- **A4.4 "no plaintext … including in export".** This is a reasonable inference from §6 ("Plaintext password storage is not permitted") plus §10 ("hashed-password login"), but the spec doesn't say it. Mark it as derived.

## 3. Test cases that contradict the spec or can't run as written
I checked E-01 to E-15 against Appendix A by hand:
- **E-01 ✅** `Inc.` doesn't split the sentence (A.1). "registered name" is a statement phrase. The shortest match is `Acme Robotics, Inc.`. The trailing `Acme Robotics.` has no suffix, so it isn't a second value.
- **E-02 ✅** `not` is a negating phrase.
- **E-03 ✅** 12,500,000 ≠ 2,500,000.
- **E-04 ✅** 15 and 40 both fall in `11-50`. Both `employs` and `staff` are statement phrases.
- **E-05 ✅** 120 is in `51-200` and 3 is in `1-10`.
- **E-06 ✅** This holds only if the text is NFC-normalised. In NFD, `ã` is `a` + a combining mark, which is not a lowercase letter, and `São` stops being a capitalised word. State NFC in the test.
- **E-07 ✅** "Since March" is a two-word run, so there are two names.
- **E-08 ✅**
- **E-09 ✅**
- **E-10 ✅** for both `12 million dollars` and `$12M` (`M` is matched case-insensitively). Write out the full second sentence instead of `...$12M.`.
- **E-11 needs a fix.** `Facts:` is a header only at the top of the text, before the first empty line. A `Facts:` line inside prose *is* prose. Specify the placement.
- **E-12 needs a fix.** Add "and no other evidence supports a `ceo`". §4 makes a field known if *any* evidence supports it.
- **E-13 is wrong.** "Accepted only if every non-whitespace character is identical" would accept `AcmeRobotics`. The spec (L223) only allows "any run of whitespace may be written as a single space". The excerpt must equal the served substring, with each whitespace run either kept or collapsed to one space.
- **E-14 can't run.** It has no input data. Give two supporting sentences with different values.
- **E-15 needs a fix.** Allow whitespace collapse. Also check that the excerpt is from the prose, that `url` is the page it was served for and that `provider` is the provider that served it.

Other test cases:
- **T-02 can't run as written.** The live rules apply only when `NIMBLE_BASE_URL` is unset or its host is `sdk.nimbleway.com` (L409). Against a fake provider at another host, the spec instead requires the 10 s bound, and only when calls answer within 1 s; slow calls have no rule at all. Point the fake at that host name, for example with a hosts override, or drop the 30 s / 120 s claims.
- **X-02.** "the original 200 body" should read: replay → status **200** with the original body, which may be the original 202 body.
- **X-04.** Make the status per input explicit: invalid JSON → 400 `malformed_request`; everything else → 422.
- **K-03.** Also expect `state: failed` after the failed refresh.
- **I-14.** Expect 202 (see B5).
- **D-08.** An array body → 400 is a sensible reading but not stated verbatim. §5 says "Unparseable body, or a field of the wrong JSON type".
- **Arithmetic I re-checked:** I-01 to I-13, I-15, D-01 to D-07, B-01 to B-10 and the A8.1 cost table. All match the spec, including D-02 `www.www.a.test` → `www.a.test`, D-03 `www.test` → 422, and B-05 79+2 > 80.

## 4. Missing edge-case tests
- **Builds and reads:**
  - Advance the clock mid-build; `researched_at` must equal the request time.
  - A GET during a later build shows the old fields, `state: building` and the old `researched_at`.
  - First build `failed` → `researched_at` null and all six fields `unknown`. A second `POST /dossiers` then returns **200 `failed` and starts no build**; only refresh rebuilds.
- **Idempotency and concurrency:**
  - Replaying a refresh key returns 200 with the original 202 body and makes no provider call.
  - Concurrent refreshes with different keys, and a `POST /dossiers` during a refresh, produce one build.
  - Refresh of an unknown dossier gives 404, and the key is then reusable.
  - A replay after reset is a first use again.
  - A 255-char key is accepted.
  - Concurrent signups with the same email produce one 201 and one 409.
- **Budget and research:**
  - `spent_units` includes charged timeouts from `failed` builds.
  - Each refresh build makes exactly one successful domain search.
  - The research request's query contains the domain and its output-schema properties are the six field names (A8.5 has no test).
- **Appendix A boundaries:**
  - Headcount: 10/11, 50/51, 10000/10001 (→ `5001-10000` / `10001+`), `1,200` → `1001-5000`, `51-200 employees` → `51-200`, `50-60 employees` → nothing, `0` → no value, `12.5` → no value.
  - Year: 1799 → no value, 2099 → value.
  - Funding: `€12M` → not an amount; `US$`, `USD 12 million`, `$1.5k` = 1500, `$12bn`, `12,000,000 US dollars`.
  - Legal name: `Acme Robotics GmbH` (no comma), `Acme Robotics Inc` (no dot) → none, lowercase `acme robotics, inc.` kept as written, name matched via the domain form.
  - HQ city: `based in Lisbon, Portugal` → `Lisbon`; `headquartered in the city of Lisbon` → none; a 4-word capitalised run as `ceo` → none; the spec's own `Acme Robotics CEO: Sam Ortiz.`.
  - Whole-word matching: `notable` does not trigger `not`; `CEOs` does not match `CEO`; an all-caps company name still matches.
  - Sentence splitting: excerpts with two sentences, `?`/`!`, `."` and a line break all fail as single sentences; an excerpt over 500 chars can't be cited.
  - Header parsing: the first line is not a header; the header ends at the first empty line.
- **Control endpoints:**
  - Clock: `now` equal to the current time → 204; no offset → 422; wrong type → 400; a clock call before any reset.
  - After import, the destination's old tokens give 401, and a reset after import clears everything.
- **List:** 51 dossiers with no `limit` → 50 returned and `has_more: true`; `q` absent; each item has the full field shape.

## 5. Section C errors and gaps
- **Not actually missing (spec answers these):**
  - C2 live latency.
  - C3 run method.
  - C4 behaviour when Tavily is absent.
  - C1 "how the `provider_config` is chosen" is partly answered: §2 gives the Tavily `api_base_url` form, and says WebRouter's `nimble` provider reads `NIMBLE_API_KEY` and `NIMBLE_BASE_URL` from the environment.
- **Missing questions that need WebRouter docs** (I have not invented answers):
  - Does each result expose *which provider served it* and *the URL it was served for* (needed for citation `url` and `provider`)?
  - Is there a per-call timeout control (needed for the 30 s rule)?
  - Does `deep` search return the full page text, including header lines?
  - Does the research API accept an output schema?
  - Is it safe for concurrent builds?
- **Stale reference.** "Where to look" cites `main` at `5e9d153`; `main` is now `a418ebd`.

## 6. Verdict: ready after these fixes
1. Add the omitted requirements in §1 above (build time, live-mode condition, header grammar, citation semantics, import removes old credentials).
2. Re-classify B4 (→ 409), B5, B10 and B13 as settled.
3. Fix E-11, E-12, E-13, E-14, E-15, T-02, X-02, X-04 and I-14.
4. Add the §4 tests, at least the build-time, failed-first-build and Appendix A boundary ones.

Section C still blocks implementation until someone reads the WebRouter documentation.