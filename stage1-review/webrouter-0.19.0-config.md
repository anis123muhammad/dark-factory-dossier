# Approved WebRouter configuration for Stage 1 (documentation only)
Owner approval: pin WebRouter 0.19.0. No implementation started. Evidence: webrouter-version-findings.md, mock-test/.

1. **Pin:** `webrouter==0.19.0` (exact, not `>=0.12.0`; unpinned resolves to 0.19.0 anyway). Python >=3.11 (tested on 3.14.6). Wheel sha256 872bea79de040f4338715ce4185c72cf35e357733b3f341074a8f40bae9cb5a7. Spec §install text says `>=0.12.0`: 0.19.0 satisfies it.
2. **Retries off:** `provider_config={"nimble": {"max_retries": 0, ...}}` (verified by mock: 503 and dropped connection 3 requests -> 1; research create is already not retried in 0.19.0). Retry only in our service, after reserving units.
3. **Timeouts:**
   - Library default is 180 s read, 5 s connect (short connect can break the spec §8 rule: live Nimble — `NIMBLE_BASE_URL` unset or host `sdk.nimbleway.com` — must not give up on a call waiting <30 s; whole build still ends `ready`/`failed` within 300 s).
   - Pass an explicit `timeout`: a float works for all calls including research; an `httpx.Timeout` object worked for search/extract but made `submit_research` raise TypeError (mock). A float does not let connect be set separately; the 5 s connect default therefore cannot be raised that way on research. Whether connect must be >=30 s is the Builder's reading of §8 (unverified; not in source).
   - Per-call `extract(..., timeout=s)` raised DeadlineExceededError after s seconds (1 request). `search(..., timeout=s)` can raise BudgetExceededError before any request when learned p90 latency exceeds the time left (mock): handle it or prefer client-level timeout.
   - Non-live (mock) runs: spec §8 says a build whose provider calls each answer within 1 s ends within 10 s of the request; the 30 s no-give-up rule applies only to live providers. Do not shorten below 30 s for live. Exact values are chosen at implementation.
4. **One URL per extract call.**
5. **Classification (never on `.kind` alone):** unanswered/charge = DeadlineExceededError, original NimbleConnectionError, NimbleTimeoutError. Refused/cost 0 = original NimbleStatusError (status_code set). Answered, no page/charge = ExtractFailedError, or extract ProviderError with original None. 0.19.0 `.kind` is "upstream" for both a 503 and a closed connection.
6. **Mock-test results preserved:** table in webrouter-version-findings.md; scripts in mock-test/.
7. **Unverified:** grader's retry counting and mock response shapes for refusal/no-page; live Nimble behaviour and real research polling; 0.19.0 redirect error; whether connect timeout must be >=30 s; one unexplained 28 s first call on 0.19.0 (not reproduced); 0.13-0.18 changes known only from the public changelog; research citation snippets empty without trust.

## Evidence status per item
| Item | Status |
|---|---|
| Exact pin, Python >=3.11, extras not needed | Metadata read; install of 0.19.0 into a venv succeeded (mock run) |
| max_retries=0 via provider_config | VERIFIED by mock (3 -> 1 requests) |
| Float timeout works for all calls; httpx.Timeout breaks research | VERIFIED by mock |
| extract(timeout=) DeadlineExceededError; search(timeout=) may raise BudgetExceededError | VERIFIED by mock |
| Classification rules | VERIFIED by mock for 400/503/closed/timeout/no-page; stub shapes are ours (see U1) |
| Live-provider timeouts (30 s / 120 s / 300 s) | Spec text only; ASSUMPTION that a float read timeout plus service-side logic satisfies them |
| Connect timeout >= 30 s | ASSUMPTION (U4) |

## The five remaining uncertainties
U1 Grader retry counting and its mock's refusal/no-page shapes. U2 Live Nimble behaviour (research polling, citation fields). U3 0.19.0 redirect error. U4 Connect timeout requirement for the 30 s rule. U5 Unexplained 28 s first call on 0.19.0.
