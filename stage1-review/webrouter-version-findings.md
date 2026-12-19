# WebRouter 0.19.0 vs 0.12.0 (read-only source inspection, nothing executed)
Wheels: 0.12.0 sha256 d3735f8c...7b7a; 0.19.0 sha256 872bea79...b5a7 (both match PyPI). v2.1 preserved in v2.1/.

| Point | 0.12.0 | 0.19.0 |
|---|---|---|
| Nimble transport | Nimble SDK `nimble-python<2,>=1.5.0` via extras search/extract/research/all | Own httpx REST client (`_nimble_http.py`); NO nimble-python dependency; extras `search`/`research` exist but are EMPTY |
| Spec install `webrouter[search,extract,research]>=0.12.0` | resolves | resolves (extras accepted); `extract` extra now pulls liteparse (+pywin32 on Windows) |
| search/extract `timeout=` | absent (use `call_deadline` ctx mgr) | present (`client_search.py`, README quickstart) |
| Depth map | lite/fast/deep -> lite/standard/standard+full_content | same mapping retained |
| Nimble extract non-success status | failures entry | still treated as only `success` = fetched (others arrive HTTP 200, no content) |
| Nimble errors | SDK exceptions | `NimbleStatusError` (answered non-2xx = refused), `NimbleConnectionError`/`NimbleTimeoutError` (no answer), base `NimbleAPIError` |
| Default timeout / retries | SDK defaults, retries 0 under deadline | 180 s request, 5 s connect, max_retries 2; retry statuses 408/409/429 + should-retry header |
| Surface size | baseline | 446 differing entries, 305 files new |

## Refused vs unanswered (Task 2 evidence, source-level only)
0.19.0 gives a clean split: HTTP answer (NimbleStatusError, has status_code/response) = refused; NimbleConnectionError/NimbleTimeoutError = never answered. WebRouter wraps these into ProviderError (original=...); how `types_errors.classify` maps them is delegated to Builder (#6). In 0.12.0 the same split rests on SDK exception classes, not yet traced. Retries (default 2) can multiply cost per call: budget accounting must be checked before relying on defaults.

## Recommendation (needs owner approval)
Pin an exact version; do not leave `>=0.12.0` open (it resolves to 0.19.0 anyway, and the README says API may change before 1.0).
- Preferred: `webrouter==0.19.0` — per-call timeouts for the 30/120/300 s live rules, explicit error classes, no SDK-version coupling. Risk: larger unreviewed surface, retries default 2 (set max_retries / deadline explicitly), and the grader's mock Nimble may assume SDK-like behaviour (unknowable).
- Fallback: `webrouter==0.12.0` — the version fully read for Section C, but no `timeout=` and requires deadline workaround.
Not verified: runtime behaviour of either version (not installed/executed), grader mock behaviour, 0.13–0.18 intermediate changelog.

## Addendum: Builder Task #6 (source-only, nothing run; nimble-python 1.6.0 read for 0.12.0)
- 0.12.0 rule: DeadlineExceededError -> unanswered (charge); ProviderError.original is APIStatusError -> refused (0), test BEFORE APIConnectionError (incl. APITimeoutError) -> unanswered (charge); single-URL extract ProviderError with original None -> 200 non-success = answered, no page (charge).
- 0.19.0 rule: DeadlineExceededError or original NimbleConnectionError/NimbleTimeoutError -> unanswered; original NimbleStatusError (status_code not None) -> refused. Do NOT classify on `.kind` alone: connection errors without DNS failure/refused fall to kind="upstream", same as 5xx; non-public hosts (local mock) never "unreachable". Extract no-page failures carry the PAGE's status, not Nimble's.
- Always one URL per extract call (0.12.0 multi-URL folds errors into strings, losing the exception).
- Retries: both default max_retries=2 (timeouts, connection errors, 408/409/429/5xx) => one timed-out call can be 3 requests; spec §9 charges unanswered calls, so a research start could cost 75 not 25. Both set max_retries=0 under call_deadline. Builder reading: set connect timeout >= 30 s for live Nimble (default 5 s) — interpretation of §8, not in source.
- Unverified: grader counting of retries, mock refusal/no-page shapes, 0.19.0 no-page single-URL extract, 0.19.0 provider_config->max_retries pass-through.
- Mock test plan (7 cases: 400, 503, slow reply, closed connection, 200 non-success extract, call_deadline, research start) described in Builder's message; not built.

## Runtime mock test (executed; scripts in stage1-review/mock-test/)
Local stub only, dummy key. Python 3.14.6, webrouter 0.12.0 (+nimble-python 1.6.0) and 0.19.0, separate venvs outside the repo. Request count = stub hits per logical call.

| Case | 0.12.0 defaults | 0.12.0 max_retries=0 | 0.19.0 defaults | 0.19.0 max_retries=0 |
|---|---|---|---|---|
| extract 400 | 1 req, original=BadRequestError | 1 | 1, NimbleStatusError status_code=400 kind=bad_request | 1 |
| extract/search 503 | **3**, InternalServerError | **1** | **3**, NimbleStatusError 503 kind=upstream | **1** |
| connection closed | **3**, APIConnectionError | 1 | **3**, NimbleConnectionError status=None kind=upstream | 1 |
| read timeout (1 s) | n/a (default 180 s) | 1, APITimeoutError | n/a | 1, NimbleTimeoutError kind=timeout |
| extract 200 status=blocked | 1, ProviderError original=None | 1 | 1, ExtractFailedError original=None kind=upstream | 1 |
| research create 503 | **3** | **1** | **1** (no create retry by default) | 1 |
| research create read timeout | – | 1, APITimeoutError | – | 1, NimbleTimeoutError |
| `timeout=` kwarg search/extract | TypeError (not supported) | – | extract: DeadlineExceededError after 1 s, 1 req; search: BudgetExceededError ("p90 1.3s > 0.9s left") — latency-aware skipping | – |

Confirmed: retries triple requests on 503 and dropped connections; `provider_config={"nimble": {"max_retries": 0}}` works on both; research create is retried only on 0.12.0 (up to 3 runs = 75 units).
Confirmed: 0.19.0 `.kind="upstream"` for both 503 refusals and closed connections, so classify on `original` type (NimbleStatusError vs NimbleConnectionError/NimbleTimeoutError) or `DeadlineExceededError`. 0.12.0 ProviderError has no `.kind`/`.status_code`.
Confirmed: a no-page extract (200, status != success) raises `ProviderError(original=None)` on 0.12.0 and `ExtractFailedError(original=None)` on 0.19.0: answered, charge.
Quirks found: (1) passing an `httpx.Timeout` object as `timeout` worked for extract/search but made `submit_research` raise TypeError (0 requests); use a float for research (connect timeout cannot be set separately that way). (2) 0.19.0 `search(timeout=...)` raised BudgetExceededError before any request when learned p90 latency exceeded the remaining time, which a service must handle. (3) One 0.19.0 first call took 28 s on import/warm-up (not reproduced; unexplained).
Not tested / unverified: grader counting of retries, grader mock's real refusal and no-page response shapes, redirect error in 0.19.0, live Nimble behaviour, real research polling.

## Proposed 0.19.0 configuration (documentation only)
- Pin `webrouter==0.19.0`, Python >=3.11. Install `webrouter` (extras not needed for Nimble; `extract` extra pulls liteparse, avoid unless needed).
- `WebRouter(provider="nimble", provider_config={"nimble": {"max_retries": 0, "timeout": 120.0}})`, keys from env; `NIMBLE_BASE_URL` honoured.
- Retries done by the service itself, after reserving units; one URL per extract call.
- Classification: DeadlineExceededError / original NimbleConnectionError / NimbleTimeoutError => unanswered, charge; original NimbleStatusError => refused, cost 0; ExtractFailedError or original None on extract => answered, no page, charge. Never use `.kind` alone.
- Handle BudgetExceededError from `timeout=`; prefer an explicit client-side timeout float.
- Differences vs 0.12.0: no nimble-python; `timeout=` on search/extract; research create not retried; ProviderError gains kind/status_code/retryable (0.13); ExtractFailedError (0.14); extract refuses non-HTTP(S) URLs (0.16); redirects raise (0.19); research snippet empty without trust (0.13+). Source: Builder task #7 reading of public CHANGELOG.
