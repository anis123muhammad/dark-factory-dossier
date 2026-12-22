# Nimble and WebRouter Integration Research

**Task:** Issue #3 — Nimble and WebRouter Integration Research  
**Track:** Dossier — Stage 1: company profiles  
**Owner:** Raghvendra Dubey  
**Status:** Research/documentation only; no application integration implemented.

## 1. Executive summary

Dossier Stage 1 researches a company from its normalized web domain and stores a six-field profile with evidence-backed citations. The provider boundary is strict:

- **Nimble is mandatory.** The service must be able to research companies using Nimble alone. The live submission and optional live judging provide a working Nimble key only.
- **Tavily is optional.** Its absence must not prevent research when Nimble answers.
- **WebRouter is the only permitted provider access path.** Provider calls must go through the Python package `webrouter`, imported as `web_router`, either in-process or through a Python helper process inside the service container.
- Each dossier build has an **80-unit maximum provider budget**.
- Provider evidence must be preserved accurately. A value may be asserted only when a provider-served excerpt supports it under Appendix A of the Stage 1 specification.

This document translates those requirements into an integration flow, configuration checklist, cost model, failure-handling guidance and review checklist. It does not implement the integration.

## 2. Source-of-truth requirements

The authoritative source is the [Dossier Stage 1 specification](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md), especially sections 2, 4, 8, 9 and Appendix A.

The six required dossier fields are:

| Field | Expected value |
|---|---|
| `legal_name` | Registered/legal company name |
| `hq_city` | Headquarters city only |
| `ceo` | Full name of chief executive |
| `founded_year` | Integer year |
| `headcount_range` | One of the specified employee bands |
| `funding_total` | Total equity funding in whole US dollars |

Every known field must contain one or more citations. Each citation must include the source URL, an excerpt copied from provider-served page text (whitespace may be collapsed), and the provider name. Unknown fields must have `value: null` and an empty citations list.

The specification further requires exactly one successful search per build whose query is exactly the normalized company domain. Other successful searches must use other queries naming the company. A research run must name the domain and request the six fields using their exact schema property names.

## 3. WebRouter package and permitted integration boundary

### Required dependency

The Stage 1 specification requires the stage folder's dependency manifest to list:

```text
webrouter>=0.12.0
```

It gives this installation command for the provider capabilities:

```sh
pip install "webrouter[search,extract,research]>=0.12.0"
```

The package distribution is named `webrouter`; its Python import module is `web_router`. The `search`, `extract` and `research` extras/capabilities are relevant to the required research workflow.

**Version note:** The lower bound above is the challenge requirement. The public WebRouter documentation is continuously updated and currently describes newer releases as well. The team should lock and test the exact resolved version in its dependency lockfile rather than assuming every feature in the latest online docs exists in every older release allowed by the lower-bound constraint.

### Integration restriction

All provider traffic must pass through WebRouter. Direct HTTP requests to Nimble or Tavily, direct use of their SDKs, or an alternate scraping/search client would violate the Stage 1 provider restriction.

The service may be implemented in any language. If it is not Python, the specification permits a Python helper process inside the same Docker image to call `web_router`. The helper is still part of the containerized service; it must not become a separate external service.

### Relevant WebRouter methods

| Method | Purpose in Dossier |
|---|---|
| `search()` | Discover company pages and obtain result titles, URLs and descriptions/snippets; depth controls how much page text is returned. |
| `extract()` | Fetch the full page content for selected URLs, preferably as Markdown, so citations can be copied from actual prose. |
| `research()` | Run multi-step research for all six fields and request structured output using the field names from the spec. |

WebRouter normalizes provider responses and exposes the provider that actually answered. For search and extraction, inspect returned results/documents and failures rather than assuming every requested page succeeded. Extraction can partially succeed: usable documents and per-URL failures are separate.

## 4. Nimble provider integration

### Mandatory role

Nimble is the default and required provider. The service must be capable of completing company research with Nimble alone; Tavily is not a substitute for this acceptance criterion.

The specification identifies two deployment variables:

| Variable | Purpose |
|---|---|
| `NIMBLE_API_KEY` | Nimble credential |
| `NIMBLE_BASE_URL` | Base URL for the Nimble provider endpoint |

WebRouter's Nimble provider reads these values from the process environment. The key is an opaque, non-empty string. Do not hard-code it, commit it, print it in logs, or place it in documentation examples.

### Expected research flow

1. Normalize the domain according to the Dossier spec before constructing provider queries.
2. Make one successful search with the exact normalized domain as the query. Track this separately so retries or fallback do not accidentally create multiple qualifying exact-domain searches.
3. Make any additional searches with distinct queries that name the company, to discover authoritative company pages and independent evidence.
4. Extract useful result URLs through WebRouter. Prefer Markdown for readable prose and verbatim evidence capture.
5. Run Nimble research for the normalized domain, asking for all six fields with output-schema property names exactly matching the API field names.
6. Preserve the raw provider-served evidence, URLs, provider identity and research citations needed to validate each candidate value.
7. Apply the challenge's Appendix A support rules locally. A research model's assertion alone is not sufficient: a value is known only when a qualifying excerpt supports it.
8. Return unknown for any field without supporting evidence. Do not infer, fill gaps from general knowledge, or fabricate citations.

### Response and evidence handling

For every WebRouter response, record at least the method, provider, elapsed time, reported/estimated cost where available, and outcome. For each extracted document, retain its exact URL and text. For each failed URL, retain its failure reason for diagnostics.

Nimble research can return structured output and citations. The challenge's acceptance rule is stricter than simply receiving a structured answer: each field's selected value must be backed by a provider-served excerpt that satisfies Appendix A. If a research citation is only a source reference without an excerpt, retrieve the relevant page through WebRouter and locate a qualifying sentence in the returned text before asserting the value.

## 5. Optional Tavily provider integration

Tavily may be used as a supplementary search/extraction provider, but the service must continue to work if Tavily is not configured or is unavailable while Nimble works.

| Variable | Purpose |
|---|---|
| `TAVILY_API_KEY` | Tavily credential |
| `TAVILY_BASE_URL` | Optional Tavily endpoint base URL supplied to WebRouter configuration |

The Stage 1 specification explicitly shows the Tavily base URL configuration shape:

```python
provider_config = {
    "tavily": {
        "api_base_url": TAVILY_BASE_URL
    }
}
```

The Tavily key is read by WebRouter from `TAVILY_API_KEY`. The base URL is passed through `provider_config` as shown above. Do not invent a second direct Tavily client or call its API outside WebRouter.

**Fallback rule:** Tavily's absence must not block a build. If Tavily is configured as an additional provider, a failure from Tavily should be recorded and handled without suppressing successful Nimble evidence. Do not make Tavily a required startup dependency or a hard prerequisite for the service's health check.

## 6. Domain-to-dossier provider workflow

Recommended logical sequence for a build:

```text
POST /dossiers or POST /dossiers/{domain}/refresh
        |
        v
Normalize and validate company domain
        |
        v
Nimble search: query exactly = normalized domain (one successful search)
        |
        v
Additional company-naming searches through WebRouter
        |
        v
Extract selected URLs through WebRouter
        |
        +------> Optional Tavily search/extract evidence
        |
        v
Nimble research run with six-field structured schema
        |
        v
Collect provider-served pages, claims, citations and failures
        |
        v
Apply Appendix A support/normalization rules per field
        |
        v
Store known values with supporting excerpts; otherwise unknown
        |
        v
Complete build as ready, or failed if no provider call succeeded
```

This is a research-level sequence, not a prescribed implementation. The implementation team must preserve the spec's asynchronous build behavior, single-build-per-dossier rule, concurrency/idempotency semantics and provider-call restrictions.

### Evidence validation reminders

- An excerpt must be one sentence under Appendix A.1.
- It must name the company by normalized domain or the domain-derived company name.
- It must contain the correct field's statement phrase and a value in that field's required format.
- It must not contain a negating phrase listed in Appendix A.3.
- Every value of the field's format appearing in that excerpt must normalize to the same selected value.
- Citations must be copied from provider-served prose, not from page headers or a generated summary.
- If several values are supported, choose one and cite only excerpts supporting that selected value.

## 7. Provider cost model and 80-unit budget

The Stage 1 specification assigns these costs:

| Provider call | Cost |
|---|---:|
| Nimble search — `lite` | 1 unit |
| Nimble search — `fast` | 5 units |
| Nimble search — `deep` | 15 units |
| Tavily search — `lite` | 8 units |
| Tavily search — `fast` | 16 units |
| Tavily search — `deep` | 16 units |
| Nimble extract | 1 unit per URL requested |
| Tavily extract | 2 units per URL requested |
| Nimble research run | 25 units when started |

Important billing details from the spec:

- A search returns at most 10 results, regardless of the requested result count.
- A provider call refused with an error status costs zero.
- A timeout or connection failure costs the call's listed units, even if no answer arrives.
- Extract charges per URL requested, including URLs for which no page is returned.
- Research costs 25 units when started; polling/checking/collecting the same run costs nothing.
- A build must stop making provider calls before total spending would exceed 80 units.
- The dossier's `spent_units` is cumulative across all builds since the dossier was created.

### Budget-planning implications

A Nimble research run consumes 25 units, leaving at most 55 units for all searches and extracts in that build. One conservative illustration (not a mandated call plan) is:

- One Nimble lite exact-domain search: 1 unit.
- One Nimble research run: 25 units.
- Up to 29 Nimble URL extracts: 29 units.
- Total: 55 units, leaving 25 units of headroom for additional searches/extracts if needed.

This illustration is not a recommendation to extract every result. The actual plan should select relevant pages and maintain a live per-build ledger. Before starting any call, calculate its maximum possible cost and skip it if it would exceed the remaining budget. Avoid blind retries: failed network calls may still consume units.

## 8. Environment and Docker configuration checklist

The deployment contract supplies:

| Variable | Required? | Notes |
|---|---|---|
| `PORT` | Yes at runtime, default 8080 | Listen on `0.0.0.0`; honor the supplied port. |
| `NIMBLE_API_KEY` | Required for live Nimble provider use | Never expose in logs, source, docs or Git history. |
| `NIMBLE_BASE_URL` | Optional deployment override | If unset, the spec identifies the live Nimble host as `sdk.nimbleway.com`. |
| `TAVILY_API_KEY` | Optional | Tavily must not be necessary for a Nimble-only build. |
| `TAVILY_BASE_URL` | Optional | Pass to WebRouter using the specified Tavily `provider_config` shape. |

Docker/build checks:

- Install `webrouter[search,extract,research]>=0.12.0` inside the image build.
- Include the Python runtime and helper dependencies in the same image if the service uses a helper process.
- Do not rely on host-installed Python packages, local `.env` files, mounted source code or a second service.
- The container must start with `-e PORT=<port>` and the requested port mapping.
- The service must become healthy within 60 seconds.
- Runtime network access is restricted to the provider endpoints allowed by the Stage 1 specification. Do not depend on unrelated web hosts, telemetry endpoints or external services at runtime.
- The service must stay within 2 vCPU and 3 GiB memory.
- Provider calls are made only during dossier creation/refresh; reading or listing dossiers and health checks must not make provider calls.

## 9. Failure scenarios and mitigations

| Failure | Expected handling / mitigation |
|---|---|
| Missing or empty Nimble key | Treat as provider configuration failure; report clearly in internal diagnostics, do not expose the key, and do not silently claim a successful build. Live judging provides a working Nimble key. |
| Invalid/rejected key (401/403) | Classify as authentication failure. Do not retry the same credential repeatedly. Keep the provider error separate from an empty search result. |
| Rate limit (429) | Record provider and status. Retry only when justified and within the build deadline/budget; account for possible charges if the request timed out rather than being refused. |
| Provider timeout | Record timeout and provider. A timed-out request may still cost its units. Avoid automatic unbounded retries. |
| Network/DNS/TLS failure | Distinguish unreachable/network failure from a provider's content response. Verify the configured base URL and Docker runtime allowlist. |
| Invalid or unsupported request option | Validate WebRouter method parameters and provider mappings. WebRouter can reject options a selected provider does not support; do not assume every option maps identically. |
| Empty search results | Treat as no evidence from that call, not as proof that the company/field does not exist. Try a different company-naming query within budget. |
| Partial extraction | Use successful documents and record per-URL failures. Do not treat missing documents as empty evidence or invent content. |
| Bot challenge, login wall or HTTP error page | Do not treat the page as company evidence. WebRouter's extraction layer can report such pages as failures/warnings. |
| Malformed/unusable research output | Validate schema and each field independently. Reject malformed values and unsupported claims; use qualifying extracted prose or mark the field unknown. |
| Tavily unavailable | Continue with Nimble. Tavily is optional and must not be a startup or build prerequisite. |
| Duplicate/replayed build request | Rely on the API's required idempotency and one-build-per-dossier rules; do not issue duplicate provider work for a successful replay. |
| Retry after timeout | Check whether the original research job can be resumed/collected before starting a new run. A second research run incurs another 25 units. |
| Docker dependency mismatch | Build from the declared dependency manifest in a clean image; lock and test the actual resolved WebRouter version. |
| Secrets in logs or Git | Redact credentials and scan repository history before submission. |

WebRouter's documented error taxonomy distinguishes authentication, rate-limit, bad-request, timeout, target, network-blocked, unreachable and upstream failures. Preserve the structured error kind/status where available; do not reduce every failure to “no results”.

## 10. Operational recommendations for the implementation team

1. Create one explicit provider adapter boundary around WebRouter. No service module should call provider APIs directly.
2. Initialize a reusable router/client rather than creating a new client for every request; close it cleanly on shutdown.
3. Keep provider selection explicit for the mandatory Nimble research run. Do not rely on generic `auto` selection if that could allow another provider to satisfy the call instead of Nimble.
4. Use Tavily only as an optional supplementary search/extract provider, with its configuration isolated from Nimble.
5. Maintain a per-build cost ledger that charges attempted calls according to the challenge rules, including timed-out calls and each requested extract URL.
6. Make provider work asynchronous relative to the dossier-creation API response, as required by the build lifecycle.
7. Preserve exact provider-served source text and source URLs until evidence validation and citation persistence are complete.
8. Keep research output as candidate claims, not automatically trusted final values.
9. Test the mandatory Nimble-only path separately from the optional Nimble-plus-Tavily path.
10. Test missing credentials, invalid credentials, timeout, empty results, partial extraction, malformed structured output, and budget exhaustion.

## 11. Review and acceptance checklist

- [ ] Dependency manifest lists `webrouter>=0.12.0`.
- [ ] Docker build installs the search, extract and research capabilities.
- [ ] All provider access is through `web_router`.
- [ ] Nimble-only research works with `NIMBLE_API_KEY` and optional `NIMBLE_BASE_URL`.
- [ ] Exactly one successful exact-normalized-domain search is made per build.
- [ ] Other successful search queries name the company and are not duplicates of the exact-domain query.
- [ ] Research asks for all six required field names in structured output.
- [ ] Extracted evidence is provider-served text, and citation excerpts are copied accurately.
- [ ] Appendix A support rules are applied before a field becomes known.
- [ ] Tavily configuration uses `TAVILY_API_KEY` and the specified `provider_config["tavily"]["api_base_url"]` mapping.
- [ ] Missing/unavailable Tavily does not prevent Nimble research.
- [ ] Per-build provider spending never exceeds 80 units.
- [ ] Timeout, authentication, rate-limit, partial-result and malformed-response paths are handled without 5xx leakage.
- [ ] Runtime provider network access complies with the Stage 1 allowlist.
- [ ] No credentials are committed or printed.

## 12. References

### Challenge source of truth
- [Dossier — Stage 1: company profiles](https://github.com/band-ai/sf-buildathon-2026/blob/main/challenges/dossier/spec/stage-1.md) — provider restriction, environment variables, evidence rules, API lifecycle, cost table and Appendix A.

### WebRouter official documentation
- [Introduction](https://docs.webrouter.net/) — package purpose, provider abstraction and basic usage.
- [Quickstart](https://docs.webrouter.net/quickstart) — installation, `web_router` import, search, extract and named provider examples.
- [Configuration](https://docs.webrouter.net/configuration) — environment-based credentials and provider configuration.
- [Provider support](https://docs.webrouter.net/providers) — supported methods and provider capability matrix.
- [Search](https://docs.webrouter.net/search) — search depth and timeout behavior.
- [Extract](https://docs.webrouter.net/extract) — Markdown extraction, partial failures and timeout behavior.
- [Research](https://docs.webrouter.net/research) — structured output, research jobs, citations and cost metadata.
- [Errors](https://docs.webrouter.net/errors) — provider error kinds and retryability.
- [Running in production](https://docs.webrouter.net/production) — shared clients, timeouts and network behavior.

### Nimble official documentation
- [Nimble Docs](https://docs.nimbleway.com/home) — product/API overview and official SDK/API references. For this challenge, use Nimble only through WebRouter, not through the direct SDK/API examples on Nimble's site.

---

**Scope statement:** This is an integration research deliverable for Issue #3. It does not add provider code, alter application source, claim live credentials were tested, or assert that the service implementation has passed provider integration tests.
