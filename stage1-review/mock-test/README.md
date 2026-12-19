# WebRouter mock test (documentation/test only; not application code)
Local stub HTTP server on 127.0.0.1 (random port), dummy key, `NIMBLE_BASE_URL` pointed at it. No real provider was called.
Run: venvs outside the repo with `webrouter==0.12.0[search,extract,research]` (pulls nimble-python 1.6.0) and `webrouter==0.19.0`; Python 3.14.6. `python mock_test.py`, `python mock_test2.py`.
Request count = requests the stub received for ONE logical call.
