# Running the Dossier service

Build and start the service (one command, no other setup):

```sh
docker build -t dossier . && docker run --rm -p 8080:8080 -e PORT=8080 -e NIMBLE_API_KEY="$NIMBLE_API_KEY" -e NIMBLE_BASE_URL="$NIMBLE_BASE_URL" dossier
```

Then `GET http://localhost:8080/health` answers `200 {"status": "ok"}`.

## Environment

| Variable | Use |
|---|---|
| `PORT` | Port to listen on (default `8080`) |
| `NIMBLE_API_KEY` | Nimble credential, read by WebRouter |
| `NIMBLE_BASE_URL` | Nimble endpoint; unset means live Nimble (`sdk.nimbleway.com`) |
| `TAVILY_API_KEY`, `TAVILY_BASE_URL` | Accepted but not used: the service researches with Nimble alone |

## Notes

- One container, one process, in-memory state (state does not survive a restart).
- Every provider request goes through WebRouter (`webrouter==0.19.0`, provider `nimble`, retries off).
- Tests (outside the image): `pip install -r requirements-dev.txt && python -m pytest -q`.
