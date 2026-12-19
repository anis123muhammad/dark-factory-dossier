# Builder Task #6 report (refused vs unanswered), preserved from room message 268f3976 (source-only, nothing run)
Read: webrouter 0.12.0 (d3735f8c...), 0.19.0 (872bea79...), nimble-python 1.6.0 (b0f07002...; latest satisfying <2,>=1.5.0).

## 1. Classification rule
0.12.0 (nimble-python 1.6.0): search/research errors wrapped as ProviderError(original=<SDK exc>) (base.py:152-168); single-URL extract failure re-raised untouched (base.py:458-466). SDK exceptions: APIStatusError(.status_code), APIConnectionError, APITimeoutError(APIConnectionError).
- DeadlineExceededError -> unanswered, charge.
- original is APIStatusError -> refused, cost 0; test BEFORE the connection check.
- original is APIConnectionError (incl. timeouts) -> unanswered, charge.
- single-URL extract ProviderError with original None -> Nimble answered 200 with non-success status: answered, no page, charge (nimble.py:248-250, base.py:430-433, :478-479).
- anything else, e.g. APIResponseValidationError -> answered, charge (Builder policy; spec does not name it).
0.19.0 (own client): _nimble_http.py:46-62 httpx.TransportError -> NimbleTimeoutError if TimeoutException else NimbleConnectionError (_unanswered :113-115); non-2xx -> NimbleStatusError(.status_code). ProviderError.__init__ copies classify(original) into .kind/.status_code (exceptions.py:294-305).
- DeadlineExceededError or original NimbleConnectionError (incl. NimbleTimeoutError) -> unanswered, charge.
- original NimbleStatusError (status_code not None) -> refused, cost 0.
- Do NOT classify on e.kind alone: types_errors.py:100-134, a connection error without DNS failure/connection-refused falls to kind="upstream", same as a 5xx (:128); refused by a non-public host (local mock) is not "unreachable" (types_errors_network.py:59); only NimbleTimeoutError gets kind="timeout".
- Extracts: a no-page ExtractFailure carries the PAGE's status (nimble.py:163-166), so do not key on status_code for extracts.
For both versions: one URL per extract call (0.12.0 multi-URL folds per-URL errors into failure strings, base.py:309-316).

## 2. Cost: SDK retries multiply cost
0.12.0 path: nimble-python DEFAULT_MAX_RETRIES=2, DEFAULT_TIMEOUT=httpx.Timeout(180, connect=5.0); _base_client.py:1012-1039 retries timeouts/connection errors; :775-803, :1055 retry 408, 409, 429, 5xx. 0.19.0: same defaults (constants_nimble.py:59,65,68; retry statuses {408,409,429}+5xx in _nimble_errors.py:78-83). One timed-out call can be 3 provider requests; spec §9 charges unanswered calls, so a research start could cost 75 instead of 25.
Fix: max_retries=0 (automatic under call_deadline in both versions); 0.12.0 via provider_config={"nimble": {"max_retries": 0}} (nimble.py:116-123); 0.19.0 pass-through then unverified. Live-mode risk: 5 s connect timeout vs the 30 s rule in spec section 8; Builder suggests connect >= 30 s (interpretation, not in source).

## 3. Unverified
grader counting of SDK retries; mock refusal/no-page shapes; 0.19.0 no-page single-URL extract; 0.19.0 provider_config pass-through.
Mock test plan (7 cases): 400; 503; reply after 3 s with 1 s timeout; accept then close; extract 200 non-success; call_deadline(1) with 3 s delay; research start 200.
