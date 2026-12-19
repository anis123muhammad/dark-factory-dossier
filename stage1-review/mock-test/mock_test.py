import sys, os, threading, time, json, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
MODE = {"m": "ok"}; COUNT = {"n": 0}; PATHS = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _go(self):
        COUNT["n"] += 1; PATHS.append(self.path)
        ln = int(self.headers.get("content-length") or 0)
        if ln: self.rfile.read(ln)
        m = MODE["m"]
        if m == "close":
            self.connection.shutdown(socket.SHUT_RDWR); self.connection.close(); return
        if m == "slow": time.sleep(3)
        code, body = 200, {}
        if m == "400": code, body = 400, {"error": "bad"}
        elif m == "503": code, body = 503, {"error": "down"}
        elif m == "nosuccess": body = {"status": "blocked", "url": "http://example.test/x", "data": {}, "task_id": "t1"}
        data = json.dumps(body).encode()
        self.send_response(code); self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data))); self.end_headers()
        try: self.wfile.write(data)
        except Exception: pass
    do_GET = do_POST = do_PUT = do_DELETE = _go
srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["NIMBLE_BASE_URL"] = f"http://127.0.0.1:{srv.server_port}"
os.environ["NIMBLE_API_KEY"] = "dummy-local-key"
import httpx, web_router
from web_router import WebRouter
import importlib.metadata as md
print("webrouter", md.version("webrouter"))
variants = {"defaults": {}, "retries0": {"max_retries": 0, "timeout": httpx.Timeout(1.0, connect=30.0)}}
def run(label, fn, cfg):
    COUNT["n"] = 0; PATHS.clear(); t = time.time()
    try:
        r = fn(WebRouter(provider="nimble", provider_config={"nimble": cfg}) if cfg else WebRouter(provider="nimble"))
        out = "returned " + type(r).__name__ + " failures=" + str(getattr(r, "failures", None))
    except BaseException as e:
        o = getattr(e, "original", None)
        out = f"{type(e).__module__}.{type(e).__name__} original={type(o).__name__ if o else None} status_code={getattr(e,'status_code',None)} kind={getattr(e,'kind',None)} call_errors={getattr(e,'call_errors',None)}"
    print(f"{label:34s} reqs={COUNT['n']} t={time.time()-t:.1f}s {out[:300]}")
for vname, cfg in variants.items():
    for mode in ["400", "503", "slow", "close", "nosuccess"]:
        MODE["m"] = mode
        run(f"{vname}/extract/{mode}", lambda r: r.extract(["http://example.test/x"]), cfg)
    MODE["m"] = "503"; run(f"{vname}/search/503", lambda r: r.search("acme corp", max_results=3), cfg)
    MODE["m"] = "slow"; run(f"{vname}/search/slow", lambda r: r.search("acme corp", max_results=3), cfg)
    MODE["m"] = "503"; run(f"{vname}/research/503", lambda r: r.submit_research("acme corp"), cfg)
    MODE["m"] = "slow"; run(f"{vname}/research/slow", lambda r: r.submit_research("acme corp"), cfg)
print("last paths", PATHS[:3])
