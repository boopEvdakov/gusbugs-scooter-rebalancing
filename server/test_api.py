"""Smoke test of the API (server must be running: python server/app.py).

    python server/test_api.py [http://127.0.0.1:8000]
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def check(name, ok):
    print(("OK   " if ok else "FAIL ") + name)
    return ok


def main():
    good = True
    st, r = call("GET", "/api/health")
    good &= check("health", st == 200 and r["ok"])
    st, maps = call("GET", "/api/maps")
    good &= check(f"list maps ({len(maps)})", st == 200 and any(m["id"] == "medium" for m in maps))
    mini = dict(name="Тестовый городок", size=8,
                cells=["RRRRWRRR", "RTRRWRMR", "RRBB=RRR", "RNBBWRPR", "RRRRWRRR", "RPRR=RTR", "RRRRWRRR", "RRRRWRRR"],
                depots=[[7, 0]],
                sensitive=[dict(type="school", name="Школа", cell=[1, 1], start_hour=7, end_hour=16, cap=0)],
                events=[dict(type="construction", name="Стройка", cells=[[3, 2]], start=1, end=2)],
                settings=dict(days=3, scooters=120))
    st, bad = call("POST", "/api/maps", dict(mini, cells=mini["cells"][:3]))
    good &= check("reject a broken map (400)", st == 400)
    st, r = call("POST", "/api/maps", mini)
    good &= check("create map", st == 201)
    mid = r["id"]
    st, r = call("POST", "/api/feedback", dict(map_id=mid, cell=[6, 6], type="no_scooter", text="нет самоката у дома", hour=8))
    good &= check("post complaint", st == 201)
    st, r = call("POST", "/api/feedback", dict(map_id=mid, cell=[2, 2], type="parking_mess", text="тротуар заставлен"))
    good &= check("post complaint 2", st == 201)
    st, r = call("POST", "/api/feedback", dict(map_id=mid, cell=[0, 4], type="no_scooter"))
    good &= check("reject complaint on water (400)", st == 400)
    scooters = [dict(id=i, cell=[i % 8, (i * 3) % 8], battery=30 + (i * 7) % 70) for i in range(60)]
    scooters = [s for s in scooters if mini["cells"][s["cell"][0]][s["cell"][1]] not in "W="]
    st, r = call("POST", "/api/telemetry", dict(map_id=mid, scooters=scooters,
                                                 trips=[dict(origin=[1, 1], dest=[5, 5], minutes=9, hour=8)] * 5))
    good &= check("post telemetry", st == 201)
    st, r = call("GET", f"/api/stats?map_id={mid}")
    good &= check(f"stats ({r.get('scooters')} scooters, {r.get('complaints')} complaints)", st == 200 and r["complaints"] == 2)
    st, r = call("POST", "/api/plan", dict(map_id=mid, op="day", hour=10, vans=2, shift_min=150))
    good &= check(f"dispatch plan ({len(r.get('routes', []))} vans, {r.get('km')} km, violations {r.get('violations')})",
                  st == 200 and r["violations"] == [])
    st, r = call("POST", "/api/simulate", dict(map_id=mid, settings=dict(days=3), compare=True))
    good &= check("start simulation", st == 202)
    job = r["job_id"]
    for _ in range(120):
        st, j = call("GET", f"/api/jobs/{job}?result=0")
        if j["status"] in ("done", "error"):
            break
        time.sleep(1)
    good &= check(f"simulation finished: {j['status']} in {j.get('seconds')} s", j["status"] == "done")
    if j["status"] == "done":
        st, j = call("GET", f"/api/jobs/{job}")
        a, b = j["result"]["agent"]["summary"], j["result"]["baseline"]["summary"]
        print(f"     agent served {100 * a['served_rate']:.1f}% vs no rebalancing {100 * b['served_rate']:.1f}%, "
              f"profit {a['profit_per_day']:,} vs {b['profit_per_day']:,} RUB/day")
    else:
        print("     error:", j.get("error"))
    st, r = call("DELETE", f"/api/maps/{mid}")
    good &= check("delete map", st == 200)
    # shared benchmark v2
    st, cases = call("GET", "/api/v2/cases")
    good &= check("v2 case list", st == 200 and len(cases) == 1000)
    st, case = call("GET", "/api/v2/cases/edge_closure_detour")
    st, r = call("POST", "/api/v2/solve", {"case": case})
    job = r["job_id"]
    for _ in range(60):
        time.sleep(0.5)
        st, j = call("GET", f"/api/jobs/{job}?result=0")
        if j["status"] in ("done", "error"):
            break
    st, j = call("GET", f"/api/jobs/{job}")
    res = j.get("result", {})
    good &= check("v2 solve (official evaluator)", j["status"] == "done" and res["ours"]["complete"]
                  and res["replan"]["complete"] and not res["no_replan"]["ok"])
    print("ALL OK" if good else "SOME CHECKS FAILED")
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
