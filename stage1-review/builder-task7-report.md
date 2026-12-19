# Builder Task #7 report (remaining unverified behaviours), preserved from room message 5a5fc5d2 (source-only, nothing run)
Wheels 0.12.0 d3735f8c..., 0.19.0 872bea79...; U = unverified at time of writing.

## (a) Single-URL Nimble extract answered 200 with non-success status
0.12.0: nimble.py:244-250 returns failures=[...], raises nothing; resolved() (base.py:430-433) finds no documents -> _exhausted -> base.py:478-479 plain ProviderError original=None => answered, no page, charge.
0.19.0: nimble.py:154-166 ExtractFailure(status_code=<PAGE status>) -> base.py:415-418 -> _exhausted (:443-456) -> nothing_returned (_exhausted.py:13-29) raises ExtractFailedError (exceptions_typed.py:76, a ProviderError): original=None (types_errors.py:233-238), call_errors=(), url_failures=[...], status_code = page's status (_exhausted.py:28). Trap: e.status_code is not None would misread as refusal. Rule: isinstance(e, ExtractFailedError) and not e.call_errors => answered, no page, charge. A refused single-URL extract re-raises the call's own error (base.py:448-451) with original NimbleStatusError / APIStatusError.

## (b) 0.19.0 provider_config -> retries/timeout (verified in source)
client.py:150 -> _nimble_clients.py:53-76 -> base.py:153 self.options=kwargs -> _connect (_nimble_clients.py:88-94) NimbleClient(**client_kwargs); NimbleBase.__init__ (_nimble_base.py:46-75) accepts timeout (seconds, httpx.Timeout or None) and max_retries. Working config: provider_config={"nimble": {"max_retries": 0, "timeout": httpx.Timeout(<read>, connect=30.0)}}. NIMBLE_BASE_URL honoured (_nimble_options.py:24-38) while use_environment=True (client.py:122,140). 0.12.0 works the same way.

## (c) Research / submit_research
Start wrapped by _guarded -> _wrapped, ProviderError(original=...) (0.12.0 base.py:766,789; 0.19.0 :737,760): status error -> refused, cost 0; connection/timeout -> charge 25. ResearchTimeoutError (0.12.0 base.py:1046; 0.19.0 :1021) only after the run was created, already charged; carries job_id.
0.12.0 retries the CREATE: _start (nimble.py:332-334) uses _budgeted() (:318-326), only timeout set; SDK max_retries=2 applies; up to 3 runs = 75 units; max_retries=0 mandatory. 0.19.0: _start uses _budgeted(retries=0) (nimble.py:236-251, comment "a retried create ... bills a second run"); polls keep retries (free); read_or_running(..., (NimbleAPIError,)) returns a created-but-unreadable run as running job.

## (d) 0.13 to 0.18 (public CHANGELOG, github.com/Nimbleway/webrouter/blob/main/CHANGELOG.md)
0.13: search()/extract() take timeout=; timed-out extract keeps pages that arrived; ProviderError gains kind, status_code, retryable, retry_after; InvalidParameterError; max_concurrency=; Nimble research citations: field=[N], snippet stays empty without trust (research excerpts unusable as citations; recheck against served pages).
0.14: all-URLs-failed extract raises ExtractFailedError; plain-HTTP backend stops at timeout= with DeadlineExceededError.
0.15: auto-only hop timeouts/cooldowns (not for provider="nimble"); timed-out attempt stays charged.
0.16: base install includes SDKs; extract() refuses non-HTTP(S)/hostless URLs with InvalidParameterError; Nimble search refuses recency at lite.
0.17/0.18: nothing affecting us. 0.19: drops nimble-python for own httpx client; redirects raise an error; raw holds Nimble's JSON.

## U
grader counts SDK retries as separate charges; mock refusal/no-page shapes; 0.19.0 redirect error vs mock; runtime ExtractFailedError.call_errors (later observed empty in the Coordinator mock run).
