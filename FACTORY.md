\# Factory Design \& Operations — Dark Factory Dossier



\## Overview

This repository was built by a three-seat multi-agent software factory running on \*\*BAND Desktop (v0.6.3)\*\* for the \*\*Starfield Labs Dark Factory Hackathon 2026 (Dossier Challenge)\*\*.



\---



\## Agent Seats \& Configuration



| Seat Name | BAND Handle | Harness | Model | Role |

|---|---|---|---|---|

| \*\*Factory Coordinator\*\* | `akanaskhalid5/factory-coordinator` | Claude Code | Claude Sonnet 5.5 | Task planning, milestone tracking, handoffs, and evidence collection |

| \*\*Dossier Builder\*\* | `akanaskhalid5/dossier-builder` | Claude Code | Claude Opus 5.5 / Sonnet | Stage 1 implementation (M1–M5), pytest suites, and Docker delivery |

| \*\*Independent Reviewer\*\* | `akanaskhalid5/independent-reviewer` | Codex (`v0.179.0`) | `GPT-5.6-Luna` | Independent code audit, defect discovery, and fix re-verification |



\*Each seat operates under a generic mandate stored in `mandates/` (no task-specific endpoints, field names, or error codes).\*



\---



\## Design Choices \& Workflow

1\. \*\*Strict Role Separation:\*\* Implementation (`Dossier Builder`) and verification (`Independent Reviewer`) run on \*\*different harnesses and models\*\* (Claude Code vs. OpenAI Codex) to prevent blind spots and confirmation bias.

2\. \*\*Milestone Gating (M1–M5):\*\* Stage 1 was built and verified incrementally:

&#x20;  - \*\*M1:\*\* Service skeleton, Dockerfile, health check, HTTP smoke test (`smoke OK: build 7.3s, spent\_units=48, stub calls=36`).

&#x20;  - \*\*M2:\*\* Dossier API, domain validation, idempotency, concurrency (19/19 passed).

&#x20;  - \*\*M3:\*\* `webrouter\[search,extract,research]==0.19.0` with `max\_retries=0`, 80-unit budget cap (13/13 passed).

&#x20;  - \*\*M4:\*\* Verbatim evidence, attribution, frozen clock `researched\_at` (40/40 passed).

&#x20;  - \*\*M5:\*\* Export/import, reset, concurrency \& full test suite (92/92 → 94/94 passed).

3\. \*\*Low-Token Handoffs:\*\* Prompts restricted agents to concise diffs, targeted file reads, and pass/fail summaries instead of dumping full logs.

4\. \*\*Provider Safety:\*\* Pinned `webrouter\[search,extract,research]==0.19.0` with `max\_retries=0` and an enforced 80-unit budget reservation cap (`app/budget.py`).



\---



\## How the Factory Catches \& Recovers from Bad Work

During Stage 1 auditing on `feat/stage1-api`, the \*\*Independent Reviewer\*\* (Codex / `GPT-5.6-Luna`) identified \*\*two real defects\*\* that automated M1–M5 tests had missed:

1\. \*\*Zero-5xx Violation (`app/main.py:100-102`):\*\* Unexpected exceptions returned HTTP `500` instead of a non-5xx error.

2\. \*\*Invalid Path Domain Routing (`app/main.py:114`):\*\* Domains containing slashes or schemes returned a router `404` instead of HTTP `422`.



\*\*Recovery Loop:\*\*

\- `Independent Reviewer` reported both defects with exact `file:line` references.

\- `Dossier Builder` fixed both in `app/main.py` (unexpected exceptions → HTTP `400`; routes updated to `{domain:path}` → HTTP `422`), added `.gitignore`, and wrote 2 regression tests in `tests/test\_m2\_dossiers.py` (\*\*94/94 passed\*\*, commit `84757cea6fa523d11227a302473facb8e4182a91`).

\- `Independent Reviewer` independently re-checked all three items and confirmed \*\*3/3 PASS\*\*.



\---



\## Cost, Time \& Environment

\- \*\*Host Environment:\*\* Windows 11, WSL2 (Ubuntu), Docker Desktop (`29.6.1`), BAND Desktop/CLI (`0.6.3`), Python venv (`.venvs\\dossier`).

\- \*\*Session Cost (BAND Room):\*\* \~$25.90 recorded on the active room session; detailed token breakdown is in `usage.json`.

\- \*\*Stage 1 Test Execution:\*\* Full pytest suite (`94 passed, 0 failed`) completes in \~27s; Docker HTTP smoke build completes in `7.3s`.

\- \*\*Reviewer Quota Recovery:\*\* The original `Independent Reviewer` runtime (Antigravity ACP) hit a usage quota limit. The seat was switched to \*\*OpenAI Codex CLI (`v0.179.0`) / `GPT-5.6-Luna`\*\*, and `mandates/Independent Reviewer.md` was updated accordingly.



\---



\## Known Limitations \& Unverified Risks

\- \*\*U1–U5:\*\* Live Nimble/grader behaviors (redirect handling, retry counting, live connect timeouts, and an unexplained 28s first call) remain untested against live external services.

\- \*\*Mid-build export:\*\* Dropping in-flight spend during a mid-build export is the documented default behavior.



