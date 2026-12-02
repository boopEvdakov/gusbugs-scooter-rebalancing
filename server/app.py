"""Test API + static server for the full-screen map app.

    python server/app.py                 -> http://127.0.0.1:8000/app.html   (API under /api)

Standard library only (plus numpy for the engine). Simulations run in worker processes,
so the server stays responsive. Data is stored in server/data/ (maps, complaints, telemetry).
"""
import json
import os
import sys
import threading
import time
import traceback
import uuid
from concurrent.futures import ProcessPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine                                          # noqa: E402

DOCS = os.path.join(os.path.dirname(HERE), "docs")
JOBS = {}
POOL = None
LOCK = threading.Lock()

API_DOC = {
    "GET /api/health": "server status",
    "GET /api/maps": "list maps (3 benchmark templates + user maps)",
    "GET /api/maps/{id}": "one map: {size, cells[], depots[], sensitive[], events[], settings{}}",
    "POST /api/maps": "create a map (body = map JSON) -> {id}",
    "PUT /api/maps/{id}": "replace a user map",
    "DELETE /api/maps/{id}": "delete a user map",
    "POST /api/simulate": "{map_id | map, settings, features{nn,aco,explore,ga,events,quiet,bonus}, policy_kwargs, params, seed, baseline: none|full|null} -> {job_id}",
    "POST /api/depots/optimize": "{map_id | map, settings, seed, max_depots} -> {job_id}; p-median depot placement + savings",
    "GET /api/jobs/{id}": "{status: queued|running|done|error, seconds, result | error}",
    "POST /api/feedback": "{map_id, cell:[r,c], type: no_scooter|parking_mess|broken|other, text, hour} - user complaint",
    "GET /api/feedback?map_id=": "complaints of a map",
    "POST /api/telemetry": "{map_id, scooters:[{id, cell:[r,c], battery, charging}], trips:[{origin:[r,c], dest:[r,c], minutes, hour}]}",
    "GET /api/stats?map_id=": "scooter statistics: by cell, battery, trips by hour, complaints",
    "POST /api/plan": "{map_id, op: morning|day|night|deploy, hour, vans, shift_min, crew} -> van routes for the latest telemetry",
    "GET /api/v2/cases": "shared benchmark v2: list of the 1000 cases (manifest)",
    "GET /api/v2/cases/{id}": "one case of the shared benchmark",
    "POST /api/city/live/start": "simulate payload + {day, hour}: the city simulation runs to that van operation and freezes; returns the plan with A* paths per leg",
    "POST /api/city/live/{id}/block": "{cells: [[r, c]], minute}: a road block announced now; the vans on the road stop at their block and the agent re-plans",
    "POST /api/live/start": "{case_id | case, planner: ga|sa} -> live session: current solution (driven part + plan), re-planning budget (night: 3x)",
    "POST /api/live/{id}/close": "{edge_ids, at_minute} -> a road closes now: vans on the road are re-planned (A* paths + GA/SA order)",
    "GET /api/live/{id}": "current solution, closures, reroute log (format of the shared visualizer)",
    "POST /api/live/{id}/finish": "drive the rest; official benchmark.py check with the real closure times; solution + reroute log for vizualizator.html",
    "POST /api/v2/solve": "{case_id | case (v2 JSON), seed} -> {job_id}; greedy, our solver, live closures with / without re-planning, all checked by the official benchmark.py",
}


def _run_job(job_id, payload, fn="run_simulation"):
    JOBS[job_id].update(status="running", started=time.time())
    try:
        res = POOL.submit(getattr(engine, fn), payload).result()
        JOBS[job_id].update(status="done", result=res, seconds=round(time.time() - JOBS[job_id]["started"], 1))
    except Exception as e:                                        # noqa: BLE001
        JOBS[job_id].update(status="error", error=f"{type(e).__name__}: {e}")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=DOCS, **kw)

    def log_message(self, fmt, *args):
        if "/api/jobs/" not in (args[0] if args else ""):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # ---------------------------------------------------------------- helpers
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 5_000_000:
            raise ValueError("body too large")
        return json.loads(self.rfile.read(n) or b"{}")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _route(self, method):
        u = urlparse(self.path)
        parts = [p for p in u.path.split("/") if p]
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if not parts or parts[0] != "api":
            if method == "GET":
                if u.path == "/":
                    self.send_response(302)
                    self.send_header("Location", "/app.html")
                    self.end_headers()
                    return
                return super().do_GET()
            return self._send(404, dict(error="not found"))
        try:
            p = parts[1:] if len(parts) > 1 else []
            if not p:
                return self._send(200, dict(name="Scooter rebalancing test API", endpoints=API_DOC))
            if p == ["health"]:
                return self._send(200, dict(ok=True, jobs=len(JOBS), time=time.strftime("%H:%M:%S")))
            if p[0] == "maps":
                if method == "GET" and len(p) == 1:
                    return self._send(200, engine.list_maps())
                if method == "GET":
                    return self._send(200, engine.get_map(p[1]))
                if method == "POST" and len(p) == 1:
                    return self._send(201, dict(id=engine.save_map(self._body())))
                if method == "PUT" and len(p) == 2:
                    return self._send(200, dict(id=engine.save_map(self._body(), p[1])))
                if method == "DELETE" and len(p) == 2:
                    engine.delete_map(p[1])
                    return self._send(200, dict(deleted=p[1]))
            if p[0] == "city" and len(p) >= 3 and p[1] == "live" and method == "POST":
                if p[2] == "start":
                    return self._send(200, engine.city_live_start(self._body()))
                if len(p) == 4 and p[3] == "block":
                    return self._send(200, engine.city_live_block(p[2], self._body()))
            if p[0] == "live":
                if method == "POST" and p[1:] == ["start"]:
                    return self._send(200, engine.live_start(self._body()))
                if method == "POST" and len(p) == 3 and p[2] == "close":
                    return self._send(200, engine.live_close(p[1], self._body()))
                if method == "POST" and len(p) == 3 and p[2] == "finish":
                    return self._send(200, engine.live_finish(p[1]))
                if method == "GET" and len(p) == 2:
                    return self._send(200, engine.live_state(p[1]))
            if p[0] == "v2" and method == "GET" and p[1:] == ["cases"]:
                return self._send(200, engine.v2_cases())
            if p[0] == "v2" and method == "GET" and len(p) == 3 and p[1] == "cases":
                return self._send(200, engine.v2_case(p[2]))
            if method == "POST" and (p == ["simulate"] or p == ["depots", "optimize"] or p == ["v2", "solve"]):
                payload = self._body()
                job_id = uuid.uuid4().hex[:10]
                with LOCK:
                    JOBS[job_id] = dict(status="queued", created=time.time(), kind=p[0])
                fn = {"simulate": "run_simulation", "depots": "optimize_depots", "v2": "v2_solve"}[p[0]]
                threading.Thread(target=_run_job, args=(job_id, payload, fn), daemon=True).start()
                return self._send(202, dict(job_id=job_id))
            if p[0] == "jobs" and len(p) == 2 and method == "GET":
                j = JOBS.get(p[1])
                if not j:
                    return self._send(404, dict(error="no such job"))
                out = {k: v for k, v in j.items() if k != "result"}
                if j["status"] == "running":
                    out["seconds"] = round(time.time() - j["started"], 1)
                if j["status"] == "done" and q.get("result", "1") != "0":
                    out["result"] = j["result"]
                return self._send(200, out)
            if p == ["feedback"]:
                if method == "POST":
                    b = self._body()
                    return self._send(201, engine.add_feedback(b["map_id"], b))
                return self._send(200, engine.get_feedback(q["map_id"]))
            if p == ["telemetry"] and method == "POST":
                b = self._body()
                return self._send(201, engine.add_telemetry(b["map_id"], b))
            if p == ["stats"]:
                return self._send(200, engine.stats(q["map_id"]))
            if p == ["plan"] and method == "POST":
                return self._send(200, engine.plan_now(self._body()))
            return self._send(404, dict(error="unknown endpoint", endpoints=API_DOC))
        except KeyError as e:
            return self._send(404, dict(error=str(e).strip("'\"")))
        except ValueError as e:
            return self._send(400, dict(error=str(e)))
        except Exception as e:                                    # noqa: BLE001
            traceback.print_exc()
            return self._send(500, dict(error=f"{type(e).__name__}: {e}"))

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_PUT(self):
        self._route("PUT")

    def do_DELETE(self):
        self._route("DELETE")


class Server(ThreadingHTTPServer):
    # On Windows SO_REUSEADDR lets a second server silently share a busy port; refuse instead.
    allow_reuse_address = sys.platform != "win32"
    daemon_threads = True


def main():
    global POOL
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "127.0.0.1")            # HOST=0.0.0.0 to open it from other devices in the LAN
    try:
        srv = Server((host, port), Handler)
    except OSError as e:
        sys.exit(f"Port {port} is busy or not allowed ({e}). Is the server already running? "
                 f"Try another port: PORT=8080 python server/app.py")
    POOL = ProcessPoolExecutor(max_workers=2)
    print(f"Scooter app:  http://127.0.0.1:{port}/app.html")
    print(f"API index:    http://127.0.0.1:{port}/api")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        POOL.shutdown(cancel_futures=True)


if __name__ == "__main__":
    main()
