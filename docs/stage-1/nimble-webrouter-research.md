# Stage 1 Nimble and WebRouter Integration Research

- **Task:** Issue #3 — Nimble and WebRouter Integration Research
- **Author:** Raghvendra Dubey (`raghvendradubey01`)
- **Branch:** `docs/stage-1-nimble-webrouter-research-v2`
- **Deliverable:** `docs/stage-1/nimble-webrouter-research.md`
- **Specification:** [Dossier Stage 1](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md)
- **Research scope:** Provider requirements, configuration, cost model, current repository integration, and operational risks. This document does not implement or modify application code.

## 1. Executive summary

Stage 1 requires every provider request to pass through WebRouter's Python module `web_router`. Nimble is mandatory and must be sufficient by itself; Tavily is optional. The official minimum dependency is `webrouter[search,extract,research]>=0.12.0`. The current repository deliberately pins `webrouter[search,extract,research]==0.19.0`.

The current implementation uses one lazily-created, shared `AsyncWebRouter` configured with provider `nimble`, `max_retries=0`, and a configurable timeout. Search, extract, and asynchronous research submission/status checks are all routed through that adapter. The repository's current Tavily variables are documented as accepted but unused: optional Tavily support is therefore not implemented in the current Stage 1 code snapshot.

**Important distinction:** the specification's unit schedule is a challenge-specific accounting model. It is not a statement of Nimble's commercial dollar pricing.

## 2. Official WebRouter requirements

### 2.1 Dependency and supported methods

The Stage 1 specification gives this installation command:

```sh
pip install "webrouter[search,extract,research]>=0.12.0"
```

The extras are required because the service uses all three capabilities:
- **Search:** discover relevant company pages and return URLs/snippets or page content.
- **Extract:** retrieve a known URL as Markdown, HTML, or text.
- **Research:** submit a multi-step research run with a structured output schema and later inspect its status/result.

The repository pins the tested dependency set to:

```text
webrouter[search,extract,research]==0.19.0
```

The implementation imports `AsyncWebRouter` from `web_router`. It must not call Nimble or Tavily endpoints/SDKs directly; provider access must remain behind WebRouter.

### 2.2 Provider selection and client lifecycle

Use an explicit provider rather than WebRouter's automatic provider selection. Nimble is the required default for the challenge and the live judging environment guarantees a Nimble key, not a Tavily key.

Current repository pattern (illustrative excerpt, not a request to change code):

```python
from web_router import AsyncWebRouter

router = AsyncWebRouter(
    provider="nimble",
    provider_config={
        "nimble": {
            "max_retries": 0,
            "timeout": timeout_seconds,
        }
    },
    url_policy=None,
)
```

The repository caches this router in `WebRouterGateway` and reuses it for calls. This avoids creating a new client/connection pool for each provider operation. Provider clients should be closed during application shutdown if the runtime lifecycle exposes a suitable shutdown hook; verify this against the pinned WebRouter version before adding lifecycle code.

## 3. Nimble configuration and request flow

### 3.1 Environment variables

| Variable | Purpose | Handling |
|---|---|---|
| `NIMBLE_API_KEY` | Credential for Nimble | Supplied by deployment; read by WebRouter from the environment. Never print, commit, or expose it. |
| `NIMBLE_BASE_URL` | Nimble endpoint base URL | Supplied by deployment and read by WebRouter. Unset means the live Nimble endpoint. |
| `DOSSIER_PROVIDER_TIMEOUT` | Repository-specific timeout override | Not a challenge provider credential. Current gateway defaults to 60 seconds in live mode and 20 seconds in non-live mode. |

The current `app/config.py` identifies live mode when `NIMBLE_BASE_URL` is unset or its host is `sdk.nimbleway.com`. `app/providers.py` reads `DOSSIER_PROVIDER_TIMEOUT` and passes the resulting float timeout and `max_retries=0` to the Nimble provider configuration.

Do not place credentials in source files, Markdown, Docker build arguments, logs, test fixtures, or screenshots. A safe local presence check is:

```sh
[ -n "$NIMBLE_API_KEY" ] && echo "NIMBLE_API_KEY is set" || echo "NIMBLE_API_KEY is missing"
```

This prints only whether a key exists, never its value.

### 3.2 Search and extraction flow

The current `app/build.py` and `app/providers.py` implement the following flow:

1. Start one Nimble research job and run the search workflow concurrently.
2. Run a domain search using the normalized domain. The code tries `deep` first, then `lite` after a failed attempt; successful domain search is not repeated.
3. Run additional `lite` searches for the company name and queries covering CEO, headquarters, founding, employees, funding, and legal name.
4. Rank discovered URLs, preferring the company's own domain and frequently discovered URLs.
5. Extract selected URLs one URL per WebRouter call, using Markdown output.
6. Poll the research job through its job status method. Polling/status collection has zero challenge units.
7. Extract any cited URLs not already gathered, then derive values only from supporting evidence.

The implementation requests at most 10 results per search. It does not enable Nimble extract rendering, consistent with the Stage 1 specification. Each final known field must have a citation URL and a verbatim supporting excerpt; a structured research claim alone is not enough unless its citation supports the value.

### 3.3 Research flow

The research prompt names the normalized company domain and all six required field names. Its output schema uses those field names as properties:
`legal_name`, `hq_city`, `ceo`, `founded_year`, `headcount_range`, and `funding_total`.

The current implementation uses `submit_research(query, output_schema=...)`, then polls the returned job asynchronously. It collects citations (URL and snippet) from the completed response. A research job costs 25 units when started; status checks and collection cost zero units under the challenge specification.

## 4. Optional Tavily configuration

Tavily is optional. A Stage 1 service must continue to research successfully with Nimble alone when Tavily is absent or unavailable. The specification supplies:

- `TAVILY_API_KEY`: credential read by WebRouter's Tavily provider.
- `TAVILY_BASE_URL`: optional Tavily endpoint base URL, passed through WebRouter's provider configuration.

The specification's configuration example is:

```python
provider_config={
    "tavily": {
        "api_base_url": TAVILY_BASE_URL,
    }
}
```

When making Tavily calls, explicitly select `provider="tavily"` and keep the call inside WebRouter. The official spec does not require Tavily; it only permits it alongside Nimble.

**Current repository status:** `RUN.md` says `TAVILY_API_KEY` and `TAVILY_BASE_URL` are accepted but not used. The current `requirements.txt`, `WebRouterGateway`, and build orchestration use Nimble only. Do not describe Tavily as an active fallback or claim Tavily failure handling is implemented. If Tavily is added later, it must be optional, must not block Nimble-only operation, and must use the Tavily-specific unit schedule below.

## 5. Challenge unit economics

The official Stage 1 specification defines these fixed unit costs:

| Provider operation | Depth / basis | Cost |
|---|---|---:|
| Nimble search | lite | 1 |
| Nimble search | fast | 5 |
| Nimble search | deep | 15 |
| Tavily search | lite | 8 |
| Tavily search | fast | 16 |
| Tavily search | deep | 16 |
| Nimble extract | Per URL requested | 1 |
| Tavily extract | Per URL requested | 2 |
| Nimble research | Per run started | 25 |
| Research status / result collection | Per check | 0 |

Rules:
- A build may spend no more than **80 units**.
- A search returns at most 10 results, regardless of the requested result count.
- A refused provider call that returns an error status costs zero units.
- A timeout or connection failure is unanswered and costs the full call cost, even if it is unclear whether the provider received it.
- An extract that returns no page is still charged.
- Nimble extract does not set `render`.
- Research is charged when started; polling and collecting the result are free.
- The research query must identify the company by domain and the output schema must name the six fields.

The current implementation encodes the Nimble values in `app/providers.py` (`SEARCH_COST`, `EXTRACT_COST_PER_URL`, `RESEARCH_COST`) and uses an 80-unit reservation ledger in `app/budget.py`. It reserves before dispatch and settles after the outcome. Do not confuse these challenge units with invoice amounts, request quotas, or Nimble's public commercial pricing.

## 6. Authentication, timeout, and error handling

### Authentication
- WebRouter reads `NIMBLE_API_KEY` from the process environment.
- A missing, malformed, revoked, or unauthorized credential may cause a provider authentication/status error.
- Never log request headers or credential values. Report only sanitized error categories and operation names.

### Timeouts and retries
- The current repository sets `max_retries=0` explicitly. This prevents hidden automatic retries from causing duplicate or unaccounted provider spend.
- The gateway uses a float timeout from `DOSSIER_PROVIDER_TIMEOUT`; defaults are 60 seconds in live mode and 20 seconds otherwise.
- Live timing logic allows slow provider calls to complete within the overall build deadline. The research run is awaited for up to 200 seconds in the current implementation.
- A timeout/connection failure is charged at the full unit cost under the challenge rules. Do not retry blindly; any retry must be explicitly budgeted and must respect the required one-successful-domain-search rule.

### Response handling
- Search results without a usable URL are ignored.
- Search snippets are not treated as full page text when the raw provider result has no page content; those URLs are queued for extraction instead.
- Extracted pages are accepted only when a document is returned with non-empty content.
- Research citations are retained as URL/snippet pairs. Claims without a usable supporting citation do not become known field values.
- Provider exceptions are classified by exception type where possible. Unclassified failures are conservatively charged rather than assumed free.

## 7. Integration risks and mitigations

| Risk | Why it matters | Mitigation / verification |
|---|---|---|
| Missing or invalid Nimble key | All mandatory live research can fail | Verify key presence without printing it; use deployment secret injection; check sanitized authentication outcome. |
| Wrong Nimble base URL | Requests may reach an invalid endpoint or fail auth | Validate hostname/configuration without exposing credentials; test live mode detection. |
| WebRouter version drift | Methods, exceptions, and provider behavior may change | Keep exact 0.19.0 pin unless a reviewed upgrade is tested against the full suite. |
| Automatic retries | Hidden retries can duplicate cost and violate accounting | Keep `max_retries=0`; make retries explicit and budgeted. |
| Timeout / dropped connection | Full units are charged even if no answer arrives | Reserve before dispatch; settle unanswered calls at full cost; avoid unbudgeted retry. |
| Empty or malformed search results | Candidate pages may be missing or unusable | Validate URLs and content; extract valid URLs when search returns only snippets. |
| Empty extract response | No usable evidence, but the call is still charged | Treat as a charged no-page outcome; do not fabricate evidence. |
| Research job remains pending | Build can overrun its allowed time | Bound polling by the build deadline; preserve already gathered pages; do not start duplicate jobs. |
| Invalid research citation | A structured answer can assert unsupported values | Require a verbatim citation that independently supports the field under Appendix A. |
| Budget overspend under concurrency | Parallel calls can collectively exceed 80 units | Reserve units synchronously before dispatch; use a single event-loop ledger and settle each call exactly once. |
| Tavily unavailable | Optional provider may not have a key in judging | Nimble-only operation must remain complete; do not make Tavily a startup dependency. |
| Docker dependency mismatch | Runtime may lack provider extras or incompatible packages | Install the pinned WebRouter extras in the image; run clean Docker build and smoke checks. |
| Secret leakage | API keys can be exposed in commits or logs | Keep secrets in environment/secret manager; redact logs; never include values in artifacts. |

## 8. Repository implementation snapshot (reviewed)

The following facts were verified from the repository's current `main` branch while preparing this document:

| Location | Observed behavior |
|---|---|
| `requirements.txt` | Pins `webrouter[search,extract,research]==0.19.0`. |
| `app/providers.py` | Defines Nimble unit costs, classifies provider errors, and creates a shared `AsyncWebRouter` with retries disabled. |
| `app/build.py` | Orchestrates Nimble search, extraction, research submission, polling, and evidence selection. |
| `app/budget.py` | Enforces the 80-unit reservation/settlement ledger. |
| `app/config.py` | Determines live Nimble mode from `NIMBLE_BASE_URL`. |
| `RUN.md` | Documents `NIMBLE_API_KEY`, `NIMBLE_BASE_URL`, and notes Tavily variables are accepted but unused. |

This is a documentation/research deliverable only. No application source, provider configuration, Dockerfile, dependency manifest, or BAND mandate is changed by this task.

## 9. References

1. [Official Dossier Stage 1 specification](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md) — mandatory provider rules, environment variables, Tavily configuration, and §9 unit schedule.
2. [WebRouter Quickstart](https://docs.webrouter.net/quickstart) — `AsyncWebRouter`, explicit provider selection, search and extract usage.
3. [WebRouter Configuration](https://docs.webrouter.net/configuration) — environment credentials and provider configuration.
4. [WebRouter Research](https://docs.webrouter.net/research) — asynchronous research job submission and status/result handling.
5. [WebRouter GitHub repository](https://github.com/Nimbleway/webrouter) — package and method overview.
6. [Nimble Extract documentation](https://docs.nimbleway.com/nimble-sdk/web-tools/extract/quickstart) — Nimble extraction capability background.

---
**Scope confirmation:** Research and documentation only. No provider integration code was written or changed, no credentials were accessed, and no live provider call was made as part of this task.
