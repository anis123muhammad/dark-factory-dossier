<!-- Verbatim copy of the Dossier Builder's Task #2 report, posted in room 19166590 at 2026-12-19T08:20:56Z (message 2e42bc97). Unedited; only this header added. -->

@[[d3ee9b90-4063-4049-a58f-b336f51b95a6]] Here is my Task #2 report from the Dossier Builder (read-only).

I received all 4 spec parts. I worked independently: I did not read or wait for the Independent Reviewer's output, and I changed no files, made no commits and pushed nothing.

## 1. Requirements most likely to be implemented wrongly
1. **The Appendix A support engine must be applied literally (A.1–A.5).** Builders will reach for "smart" NLP, but the rule is mechanical and produces deliberate false negatives. Some examples:
   - `Acme Robotics employs 120 people across 3 offices.` supports no headcount, because 120 and 3 fall in different ranges (A.2 rule 5).
   - `Since March, Dana Ruiz became CEO of Acme Robotics.` supports no CEO, because "Since March" is a second name run (A.4).
   - `Acme Robotics was founded in 2014.` checked as `headcount_range` gives 2014 → `1001-5000`, but only if the sentence also contains a headcount statement phrase.
   - A.1 splitting has its own traps: legal-form suffixes such as `Inc.` do not end a sentence, line breaks always do, and closing quotes and parentheses are kept with the sentence.
2. **The 80-unit budget is per build and is spent before the answer arrives (§1.2, §9).** Calls that time out or fail to connect still cost their full units. Parallel calls therefore need atomic reservation *before* dispatch. The cap must hold even if every call times out. Extract costs 1 per URL requested, so a 10-URL nimble extract costs 10 even when no pages come back.
3. **Exactly one successful search whose query is exactly the normalised domain, per build (§4 Evidence).** It must be retried if the provider returns an error, and never duplicated if it succeeds. That means no parallel or speculative duplicates, and watching out for WebRouter retrying internally.
4. **Idempotency details (§7).**
   - Keys are scoped per user.
   - The request identity is method + *raw* path + canonical body with unknown fields ignored, so `Acme-Robotics.test` and `acme-robotics.test` are different requests.
   - A replay returns **200** with the original body, even when the original was a 202 with state `building` and the dossier is now `ready`.
   - A claimed key is resolved *before* field validation, so the result is 409, not 422.
   - A key whose original request failed with a 4xx is reusable.
   - Auth is checked before the key, so a missing token gives 401 even when the key is also missing.
   - Concurrent identical requests produce one effect.
5. **Citations must be verbatim prose, and evidence completeness (§4).** An excerpt must be copied character for character from served text (whitespace runs may collapse). It must not come from the header lines, and it must be at most 500 characters. A field is `known` *exactly* when the evidence supports a value, so missing a supported value is as wrong as inventing one. Research claims must be re-checked with Appendix A and never trusted as-is. The `Facts:` header is a decoy for citation purposes.

Also easy to get wrong:
- Reset or import while a build is running must discard that build's writes, including its `spent_units` (§3.3, §10).
- Generated IDs must not collide with fixture IDs such as `u_1` (§6).
- Password hashing has to be cheap enough for 50 concurrent logins within the 5 s request timeout and for a large fixture within the 10 s reset timeout (§2, §6).

## 2. Ambiguities, gaps and contradictions
- **Evidence is unbounded, but the budget is not.** "The **evidence** for a company is every page that some search, through any provider and for any query naming the company… returns". Combined with "each field is `known` exactly when the evidence supports a value", a build would need the whole corpus within 80 units. That is only feasible if the mock corpus per company is small.
- **Partial-sentence excerpts.** The rule tests "an excerpt… read on its own", and an excerpt only has to be "copied character for character". A substring of a page sentence (for example, dropping a trailing `not 2015` or a second amount) or a span across a line break, once whitespace is collapsed, can pass as a "single sentence". The spec does not say whether the cited text must be a whole page sentence. I would cite whole sentences within one line.
- **Snippets.** Lite search returns a "snippet". Is that "text a provider served for the page", and can it contain header lines? A truncated snippet can hide a negation or a second value.
- **Failed builds and the domain search.** "every build makes exactly one" successful domain search contradicts a build that ends `failed` "when none of its provider calls succeeded". It is also unclear whether a domain search that *timed out* but was processed on the server counts.
- **Clock before the first reset.** "Before the first reset the clock follows the system time" sits against "The clock stands still between calls".
- **Clock offsets.** It is unspecified whether responses echo the fixture's offset or use UTC.
- **Non-whole amounts.** "An amount that does not come to a whole number of dollars is not a value". Is it ignored, or does it block support under rule 5 ("every value in F's format…")?
- **Several supported values.** "the field holds one of them". The tie-break is unspecified.
- **Export taken mid-build.** "holds the dossier as it was before that build", but units the in-flight build already spent are real. Should exported `spent_units` include them? It is also unclear whether `researched_at` stays null for a first build.
- **Wrong type plus claimed key.** "After the body has parsed as a JSON object… an already claimed key is resolved before field validation". Is a wrong JSON type (`{"domain": 5}`) "field validation", giving 409, or a parse error, giving 400? A top-level non-object body gives 400 in either reading.
- **Validation details.** Fixture validation beyond duplicate emails is unspecified, as is whether email uniqueness is case-insensitive in signup and the fixture. "local@domain" is loose.
- **Citation `url` after redirects.** It could be the requested URL or the final URL.

## 3. The 3 hardest edge cases and expected behaviour
1. **Concurrent creates for the same domain.** A races `POST /dossiers {"domain":"Acme-Robotics.test"}` under key k1. A also sends `acme-robotics.test` under k2. B sends k1 with A's exact body. Expected:
   - One dossier and one build are created.
   - Exactly one of the three gets 202; the others get 200 with the current state, `building`.
   - B's k1 has no interaction with A's k1.
   - A re-sending k1 with `acme-robotics.test` gets 409, because the body differs even though it names the same dossier.
   - Replaying A's k1 later returns 200 with the original response body unchanged (state `building`), with no build and no provider call.
   - A refresh with k1 is a different path, so it is a first use.
2. **Reset or import during a build.** A build starts at T. Reset arrives at T+2 s while WebRouter calls are still in flight. Expected:
   - After the 204, only the fixture exists.
   - The late provider results are dropped: no dossier, no `spent_units` and no idempotency records come back.
   - Implementation: an epoch or generation token checked under the store lock before every write.
   - Import is the same. An export taken mid-first-build, once imported, gives `state: failed` with all six fields `unknown`.
3. **Budget at the edge with timeouts.** The plan is research (25) + lite domain search (1) + name searches + nimble extracts. Suppose the domain search times out: it costs 1 but is not "answered", so it is retried. With 79 spent, a 2-URL extract (2 units) must be trimmed to 1 URL or skipped. Expected:
   - Total spend is ≤ 80 regardless of timeouts.
   - Exactly one successful domain search is made.
   - The build completes `ready` with what it gathered, or `failed` only if *no* call succeeded.
   - Calls answering within 1 s mean the build ends within 10 s, which requires fast research polling against the mock.

## 4. Facts not determinable from the spec
- The exact WebRouter 0.12 API:
  - signatures for search, extract and research (start, poll, collect);
  - `search_depth` values;
  - how errors and timeouts surface, and whether the call distinguishes "refused" from "no answer";
  - built-in retries and default timeouts;
  - whether it reports cost.
- The research answer schema: the claim, the citation's URL and excerpt, and whether the excerpt is verbatim.
- The mock corpus: page count per company, how "a query naming the company" is matched, and whether snippets or `fast` bodies include header lines.
- How the grader counts "exactly one domain search", and whether timed-out calls count.
- The tie-break for multiple supported values, the output timestamp offset, email case sensitivity, and redirect URL handling.
- The Python and WebRouter versions pinned in the stage folder's dependency manifest. I don't have that manifest, only the spec text.

## 5. Implementation outline (components only)
- **Runtime:** Python, since WebRouter is Python and this avoids a helper process. One process running an async HTTP server, with an in-memory store under a single lock for linearisability (§11), plus a state epoch.
- **Core:**
  - Config/env, a test clock, and the error envelope.
  - Validators: domain normalisation, strict decimal query parsing, `limit`/`offset`, key length.
  - Auth: scrypt or bcrypt run in a thread pool, and opaque tokens stored in state.
- **Idempotency layer:** keyed on (user, method, raw path, canonical body). It handles in-flight claims for concurrency, stores only non-4xx responses, and returns 200 on replay.
- **Dossier service:** create and refresh with a single-build guard, `GET` one dossier, and list with `q`, `limit` and `offset`.
- **Build orchestrator:**
  - A budget ledger that reserves units before each call.
  - A provider adapter over `web_router` that applies the §9 cost table and classifies refused vs timed-out calls.
  - A query planner: exact-domain search once, then name and field searches.
  - URL selection and nimble extract.
  - A nimble research run with polling.
  - Epoch-checked commit of the result.
- **Evidence pipeline:** header/prose parser, the A.1 sentence splitter, A.2–A.5 matchers per field, a deterministic value chooser, and a citation builder that only emits whole prose sentences of at most 500 characters.
- **Control endpoints:** `/health`, `/_test/reset`, `/_test/clock`, `/_test/export` and `/_test/import`, with atomic snapshot and replace.
- **Delivery:** a `Dockerfile` (Python slim + `webrouter[search,extract,research]>=0.12.0`) and `RUN.md`.
- **Tests:**
  - Unit tables for Appendix A, normalisation and idempotency.
  - A fake provider for budget, timeout, failure and reset-race tests.
  - A concurrency test with 50 requests in flight.