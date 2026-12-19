# Change log: Stage 1 documentation v1 → v2

Scope: documentation and test plans only, all files untracked in `stage1-review/`. No implementation, application-code or Docker changes. Originals are preserved: `v1/requirements-checklist.md`, `v1/test-cases.md` (as first published), `builder-report.md`, `reviewer-report.md`, and the Builder's Task #4 review verbatim in `builder-task4-review.md`.

Source of truth: `official-stage-1-spec.md` (sha256 `2be81175bdafd36b8c6eb47f3467e0046b717d26d877bca9b382687dd45a2d43`). Every spec line cited below was checked against that file.

## requirements-checklist.md
| Change | Why |
|---|---|
| Header status updated to v2; states the Reviewer audit (#5) is NOT done | Reviewer hit its usage quota |
| New section A9 (13 items): build time, live-mode condition, header grammar, citation `url`/`provider`, content type, list item shape, import details, clock, Nimble-key-only, reset enabled, out-of-scope, check order, failed-build behaviour | Omitted requirements found by the Builder; quoted spec lines verified |
| B4 resolved: claimed key + different body (incl. `{"domain":5}`) → 409 | §7 order and §5's definition of 409. A wrong type with an unclaimed key remains 400. Reading is ours and the Builder's, ungraded |
| B5 resolved: refresh ignores any body | §7 "takes no body; any body sent to it is ignored" |
| B10 resolved: non-whole amount is not a value for either rule | A.5 |
| B13 resolved for `05` (valid) | §5 "plain decimal digits"; precedence among errors left to A9.12 |
| B2 marked mostly resolved | §4 "answers without an error" |
| A4.4 reworded: "no plaintext in export" marked as derived | Not verbatim in the spec |
| Section C rewritten from official sources | Owner instruction to use official documentation. Details below |
| Stale commit reference updated | `main` moved to `a418ebd` |

Not changed although the Builder suggested it (owner scope was B4, B5, B10, B13): B7 and B11 (implementer choices) and B14 (literal consequences) stay in the ambiguity table. Say if you want them reclassified.

## Section C research (what was read, and what was not)
- Read: PyPI metadata for `webrouter`; the full 0.12.0 wheel source (`client.py`, `types.py`, `types_options.py`, `exceptions.py`, `providers/nimble.py`, `providers/_deadline.py`, `constants.py` excerpts); the first lines of the public docs pages.
- Not read: the Nimble SDK, live Nimble responses, the docs pages in full, WebRouter 0.13.0 to 0.19.0 source.
- Key findings: the Nimble extract handles one URL per call; non-`success` extract statuses return as failures, not exceptions; research citations' `snippet` is not documented as verbatim; 0.12.0 has no `timeout=` on search/extract (a `call_deadline` context manager exists); the latest version is 0.19.0 and the README documents `timeout=` arguments that 0.12.0 lacks.
- Open: which version to pin; how to tell refused vs unanswered calls in code; SDK default timeouts and retries; mock corpus and grader behaviour.

## test-cases.md
Fixed: I-04, I-14, D-06, D-08, E-06, E-10, E-11, E-12, E-13, E-14, E-15, T-02, X-02, X-04, K-03, A-07. Added: D-06b, E-06b (in the E-06 row), E-11b (in the E-11 row), and section 11: N-01 to N-16 and N-A01 to N-A22 (build timing, failed first build, replay/concurrency edges, clock, list shape, Appendix A boundaries).

Reasons for the key fixes (all per the Builder's review, verified against the spec): E-13 would have accepted `AcmeRobotics` (spec allows only whitespace runs to collapse, not vanish); T-02 applied live-provider rules to a non-live base URL; E-11 and E-12 ignored that a header counts only before the first empty line and that any evidence can make a field known; E-14 had no input data; X-04 left the status codes implicit; E-06 depends on NFC text.

## Checks I made on these edits
- The rewritten rows quote the spec; I did not re-derive every Appendix A example from scratch beyond the ones in the Builder's hand-check, which I did not independently repeat. They are verified only by the Builder.
- Nothing was executed. No code, Docker or provider call was run; WebRouter files were only read.
- The N-A cases are my own derivations from Appendix A, not yet checked by anyone else.

## v2.1: fixes after the Builder's verification of v2 (message d14434a5)
All 14 items accepted after checking each against the spec text; none needed a design change.
- E-06b removed (NFD): a combining mark is not a letter, so a literal engine returns `Sa`; implementation-defined, not asserted. The error originated in the Builder's Task #4 review and was repeated here.
- E-13: removed the claim that a span across a line break fails A.1; A.1 judges "single sentence" after whitespace runs become one space.
- A6.6 now points to A9.12; A9.12 marked partly derived (only "401 before missing key" and "claimed key after object parse, before field validation" are spec-stated).
- N-07 rewritten (404, create the domain, retry the same refresh key → 202); N-08 re-login after reset; N-09 202 only for a new domain; N-A10 decimal-arithmetic note; N-A11 expected value `Acme Robotics GmbH`; N-A17 full sentence; N-A20 field-level expectation (field must still be known; cite a ≤ 500-char single-sentence substring, otherwise record an open spec question).
- T-02: run against live Nimble or verify by code review; a fake needs DNS plus a trusted TLS certificate.
- K-03: failure mix specified (error statuses cost 0; timeouts are charged).
- B2 default now "within the 80-unit budget"; B7 and B11 labelled implementer choices; B14a added (only `2,014` is genuinely open).
- Section C: added that `ExtractedDocument.url` is the URL Nimble echoes back, and that multi-URL extract folds per-URL errors into failure strings, which complicates refused-vs-unanswered classification.
Still not independently audited: the Independent Reviewer (#5) is out of quota. The Builder's two checks are the only checks beyond mine.

## v2.2: approved WebRouter 0.19.0 configuration (owner approval after Tasks #6 and #7)
- Checklist: A1.6 updated to exact pin; new A8.10 to A8.13; C2 items on version, refused-vs-unanswered and retry/timeout marked resolved; new C5 separating mock-verified, source-only and the five uncertainties U1 to U5.
- Test cases: new section 12 (W-01 to W-13), each labelled mock-verified, by inspection, or NOT verified.
- New preserved files: builder-task6-report.md, builder-task7-report.md, webrouter-version-findings.md, webrouter-0.19.0-config.md, mock-test/ (scripts, README).
- v2.1 snapshot unchanged in v2.1/. No application code or Docker files touched. Reviewer audit #5 still pending.
