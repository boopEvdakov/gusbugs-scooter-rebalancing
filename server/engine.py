"""Engine behind the test API: maps, simulations, dispatch plans, stats.
Everything runs on the shared benchmark evaluator (benchmark/bench.py) and our agent."""
import json
import os
import sys
import time
import uuid

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "benchmark"))
sys.path.insert(0, os.path.join(ROOT, "scooter_ai"))
import bench                                            # noqa: E402
import make_scenarios as ms                             # noqa: E402
from scooter_ai_policy import FEATURES, SmartAgent      # noqa: E402

DATA = os.path.join(HERE, "data")
MAPS = os.path.join(DATA, "maps")
FEEDBACK = os.path.join(DATA, "feedback")
TELEMETRY = os.path.join(DATA, "telemetry")
for d in (MAPS, FEEDBACK, TELEMETRY):
    os.makedirs(d, exist_ok=True)
BUILTIN = {"easy": "easy", "medium": "medium", "hard": "hard"}
FEEDBACK_TYPES = {"no_scooter", "parking_mess", "broken", "other"}


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    if isinstance(x, np.ndarray):
        return jsonable(x.tolist())
    return x


# ------------------------------------------------------------------ maps
def list_maps():
    out = [dict(id=k, name=f"{k} (шаблон бенчмарка)", builtin=True) for k in BUILTIN]
    for f in sorted(os.listdir(MAPS)):
        if f.endswith(".json"):
            spec = json.load(open(os.path.join(MAPS, f), encoding="utf-8"))
            out.append(dict(id=f[:-5], name=spec.get("name", f[:-5]), size=spec.get("size"), builtin=False,
                            created=spec.get("created")))
    return out


def get_map(map_id):
    if map_id in BUILTIN:
        return ms.level_as_map(map_id)
    p = os.path.join(MAPS, f"{os.path.basename(map_id)}.json")
    if not os.path.exists(p):
        raise KeyError(f"map {map_id} not found")
    return json.load(open(p, encoding="utf-8"))


def save_map(spec, map_id=None):
    errs = ms.validate_map(spec)
    if errs:
        raise ValueError("; ".join(errs))
    map_id = map_id or ("map-" + uuid.uuid4().hex[:8])
    spec = dict(spec, id=map_id, created=spec.get("created") or time.strftime("%Y-%m-%d %H:%M"))
    json.dump(spec, open(os.path.join(MAPS, f"{map_id}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return map_id


def delete_map(map_id):
    p = os.path.join(MAPS, f"{os.path.basename(map_id)}.json")
    if map_id in BUILTIN or not os.path.exists(p):
        raise KeyError(f"user map {map_id} not found")
    os.remove(p)


# ------------------------------------------------------------------ feedback & telemetry
def _jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def add_feedback(map_id, item):
    spec = get_map(map_id)
    n = spec["size"]
    cell = item.get("cell")
    if not (isinstance(cell, list) and len(cell) == 2 and 0 <= cell[0] < n and 0 <= cell[1] < n):
        raise ValueError("cell [row, col] inside the map is required")
    if spec["cells"][cell[0]][cell[1]] in "W=":
        raise ValueError("complaints can only be placed on land blocks")
    t = item.get("type", "no_scooter")
    if t not in FEEDBACK_TYPES:
        raise ValueError(f"type must be one of {sorted(FEEDBACK_TYPES)}")
    rec = dict(cell=cell, type=t, text=str(item.get("text", ""))[:500], hour=int(item.get("hour", 12)),
               time=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(os.path.join(FEEDBACK, f"{map_id}.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def get_feedback(map_id):
    return _jsonl(os.path.join(FEEDBACK, f"{map_id}.jsonl"))


def add_telemetry(map_id, payload):
    spec = get_map(map_id)
    n = spec["size"]
    scooters = payload.get("scooters", [])
    for s in scooters:
        r, c = s["cell"]
        if not (0 <= r < n and 0 <= c < n):
            raise ValueError(f"scooter {s.get('id')} outside the map")
    snap = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), scooters=scooters)
    json.dump(snap, open(os.path.join(TELEMETRY, f"{map_id}.latest.json"), "w"), indent=0)
    with open(os.path.join(TELEMETRY, f"{map_id}.trips.jsonl"), "a", encoding="utf-8") as f:
        for t in payload.get("trips", []):
            f.write(json.dumps(t) + "\n")
    return dict(scooters=len(scooters), trips=len(payload.get("trips", [])))


def stats(map_id):
    spec = get_map(map_id)
    snap_p = os.path.join(TELEMETRY, f"{map_id}.latest.json")
    snap = json.load(open(snap_p)) if os.path.exists(snap_p) else dict(scooters=[], time=None)
    trips = _jsonl(os.path.join(TELEMETRY, f"{map_id}.trips.jsonl"))
    fb = get_feedback(map_id)
    by_cell = {}
    for s in snap["scooters"]:
        k = f"{s['cell'][0]},{s['cell'][1]}"
        by_cell[k] = by_cell.get(k, 0) + 1
    bat = [float(s.get("battery", 100)) for s in snap["scooters"]]
    by_hour = [0] * 24
    for t in trips:
        by_hour[int(t.get("hour", 0)) % 24] += 1
    fb_types, fb_cells = {}, {}
    for f in fb:
        fb_types[f["type"]] = fb_types.get(f["type"], 0) + 1
        k = f"{f['cell'][0]},{f['cell'][1]}"
        fb_cells[k] = fb_cells.get(k, 0) + 1
    return dict(map=spec.get("name"), snapshot_time=snap["time"], scooters=len(bat),
                avg_battery=round(float(np.mean(bat)), 1) if bat else None,
                low_battery=sum(b < 40 for b in bat), scooters_by_cell=by_cell, trips=len(trips),
                trips_by_hour=by_hour, avg_trip_minutes=round(float(np.mean([t.get("minutes", 0) for t in trips])), 1) if trips else None,
                complaints=len(fb), complaints_by_type=fb_types,
                top_complaint_cells=sorted(fb_cells.items(), key=lambda kv: -kv[1])[:5])


# ------------------------------------------------------------------ simulation (runs in a worker process)
def _spec_with_feedback(spec, map_id):
    fb = get_feedback(map_id) if map_id else []
    return dict(spec, feedback=list(spec.get("feedback", [])) + [dict(cell=f["cell"], type=f["type"], hour=f["hour"]) for f in fb])


def _agent(features, policy_kwargs, params):
    a = SmartAgent()
    a.features = {f: int(bool(features.get(f, 1))) for f in FEATURES}
    a.policy_kwargs = dict(policy_kwargs)
    a.params = dict(params)
    return a


def _replay(sc, per_day, log, max_arcs=30):
    days = []
    rng = np.random.default_rng(0)
    for d in range(sc["days"]):
        dl = log[d]
        Z = len(sc["city"]["zones"])
        lost = np.zeros((24, Z), int)
        for h, _, z in dl["lost"]:
            lost[h, z] += 1
        hours = []
        for h in range(24):
            tr = [(t["origin"], t["dest"]) for t in dl["trips"] if t["hour"] == h]
            if len(tr) > max_arcs:
                tr = [tr[i] for i in rng.choice(len(tr), max_arcs, replace=False)]
            hh = dl["hours"][h] if dl["hours"] else {}
            hours.append(dict(s=dl["supply"][h], l=lost[h].tolist(), t=tr, bonus=hh.get("bonus", []),
                              ops=[dict(op=o["op"], km=o["km"], routes=o["routes"], violations=o["violations"],
                                        makespan_min=o.get("makespan_min", 0), incident=o.get("incident"))
                                   for o in dl["ops"] if o["hour"] == h]))
        days.append(dict(hours=hours, complaints=[[c["hour"], c["zone"], c["type"]] for c in dl["complaints"]],
                         closed=dl["closed"], events=[e["name"] for e in dl["events"]]))
    return days


def run_simulation(payload):
    """payload: {map_id | map, settings, features, policy_kwargs, params, seed, compare}"""
    t0 = time.time()
    map_id = payload.get("map_id")
    spec = payload.get("map") or get_map(map_id)
    errs = ms.validate_map(spec)
    if errs:
        raise ValueError("; ".join(errs))
    spec = _spec_with_feedback(spec, map_id if map_id and map_id not in BUILTIN else None)
    sc = ms.build_custom(spec, seed=int(payload.get("seed", 1)), overrides=payload.get("settings", {}))
    agent = _agent(payload.get("features", {}), payload.get("policy_kwargs", {}), payload.get("params", {}))
    s, per_day, log = bench.evaluate(sc, agent, log_days=range(sc["days"]), verbose=False)
    out = dict(map=dict(name=spec.get("name"), size=spec["size"], cells=spec["cells"]),
               city=dict(zones=[[z["r"], z["c"]] for z in sc["city"]["zones"]], depots=sc["city"]["depots"],
                         water=sc["city"]["water"], bridges=sc["city"]["bridges"],
                         type=[int(np.argmax(z["poi"])) for z in sc["city"]["zones"]]),
               sensitive=sc["sensitive"], events=[{k: v for k, v in e.items() if k != "road_km"} for e in sc["events"]],
               calendar=sc["calendar"], fleet=sc["fleet"]["n_scooters"],
               agent=dict(summary=s, per_day=[{k: v for k, v in d.items() if k != "lost_hz"} for d in per_day],
                          replay=_replay(sc, per_day, log),
                          alerts=agent.pol.monitor.alerts, rules=agent.pol.rules.log if agent.pol.rules else []))
    base = payload.get("baseline", "none" if payload.get("compare", True) else None)
    if base in ("none", "full"):
        # "none" = no rebalancing at all; "full" = our agent with every feature on (shows what the switched-off
        # features are worth on this map)
        ref = bench.NoRebalance() if base == "none" else _agent({}, {}, {})
        s0, pd0, log0 = bench.evaluate(sc, ref, log_days=range(sc["days"]), verbose=False)
        out["baseline"] = dict(kind=base, summary=s0, per_day=[{k: v for k, v in d.items() if k != "lost_hz"} for d in pd0],
                               replay=_replay(sc, pd0, log0))
    out["seconds"] = round(time.time() - t0, 1)
    return jsonable(out)


# ------------------------------------------------------------------ dispatch plan for "now"
def plan_now(payload):
    """Recommend van routes for the current state (telemetry) of a map.
    payload: {map_id, hour, op: morning|day|night|deploy, vans, shift_min, crew, scooters?}"""
    map_id = payload["map_id"]
    spec = _spec_with_feedback(get_map(map_id), None if map_id in BUILTIN else map_id)
    snap_p = os.path.join(TELEMETRY, f"{map_id}.latest.json")
    scooters = payload.get("scooters") or (json.load(open(snap_p))["scooters"] if os.path.exists(snap_p) else [])
    if not scooters:
        raise ValueError("no scooters: send telemetry first (POST /api/telemetry) or pass 'scooters'")
    sc = ms.build_custom(spec, seed=1, overrides=dict(days=1, scooters=len(scooters)))
    world = bench.World(sc)
    idx = {(z["r"], z["c"]): z["id"] for z in sc["city"]["zones"]}
    for i, s in enumerate(scooters):
        world.pos[i] = idx.get(tuple(s["cell"]), sc["city"]["depot"])
        world.battery[i] = float(s.get("battery", 100))
        world.charging[i] = bool(s.get("charging", False))
    world.set_day(0)
    hour = int(payload.get("hour", 10))
    opname = payload.get("op", "day")
    op = dict(name=opname, hour=hour, vans=int(payload.get("vans", 4)), shift_min=int(payload.get("shift_min", 120)),
              crew=int(payload.get("crew", 1)), for_hour=int(payload.get("for_hour", hour + 2)))
    agent = _agent(payload.get("features", {}), {}, {})
    agent.reset(bench.public_scenario(sc))
    obs = bench.observation(world, sc, 0, hour, [])
    if opname == "deploy":
        ids = np.flatnonzero(world.charging)
        routes = agent.deploy(obs, ids, op) if len(ids) else []
    else:
        routes = agent.plan(obs, op)
    res = world.run_op(op, routes, hour)                         # validate with the evaluator's hard constraints
    cells = [[z["r"], z["c"]] for z in sc["city"]["zones"]]
    pretty = []
    for r in routes:
        dep, stops = (r["depot"], r["stops"]) if isinstance(r, dict) else (sc["city"]["depot"], r)
        pretty.append(dict(depot_cell=cells[dep], stops=[dict(cell=cells[st["zone"]],
                                                              **({"pick": len(st["pick"])} if "pick" in st else {}),
                                                              **({"drop": st["drop"]} if "drop" in st else {}),
                                                              **({"reload": True} if st.get("reload") else {}))
                                                         for st in stops]))
    return jsonable(dict(op=op, routes=pretty, km=round(res["km"], 1), violations=res["violations"],
                         moved=res["moved"], note="untrained agent (no trip history): demand from the map + complaints"))


# ------------------------------------------------------------------ depot placement (runs in a worker process)
def optimize_depots(payload):
    """Where to put 1..max_depots depots and how much it saves.
    1) simulate the agent with the map's depots and count van stops per zone (weights);
    2) p-median: choose p zones minimizing sum_z w_z * min_d road_km(d, z), Simulated Annealing (Week 6);
    3) simulate again with every placement and compare km, van cost and profit.
    payload: {map_id | map, settings, seed, max_depots}"""
    import copy
    import run_fleet                                           # anneal() / pmedian_cost() from the experiment
    t0 = time.time()
    map_id = payload.get("map_id")
    spec = payload.get("map") or get_map(map_id)
    errs = ms.validate_map(spec)
    if errs:
        raise ValueError("; ".join(errs))
    spec = _spec_with_feedback(spec, map_id if map_id and map_id not in BUILTIN else None)
    sc = ms.build_custom(spec, seed=int(payload.get("seed", 1)), overrides=payload.get("settings", {}))
    cells = [[z["r"], z["c"]] for z in sc["city"]["zones"]]
    D = np.array(sc["city"]["road_km"])
    D = np.where(D >= 500, 50.0, D)                            # unreachable zones: big but finite

    def run(depots, log=False):
        s2 = copy.deepcopy(sc)
        s2["city"]["depots"] = [int(d) for d in depots]
        s2["city"]["depot"] = int(depots[0])
        summ, _, lg = bench.evaluate(s2, _agent({}, {}, {}), log_days=range(s2["days"]) if log else (), verbose=False)
        row = {k: summ[k] for k in ("served_rate", "van_km_per_day", "van_cost_per_day", "profit_per_day", "violations", "score")}
        w = np.zeros(len(cells))
        for d in (lg or {}).values():
            for o in d["ops"]:
                for r in o["routes"]:
                    for z, q in (r["events"] if isinstance(r, dict) else r):
                        if q:
                            w[z] += 1
        return row, w

    current = list(sc["city"]["depots"])
    cur_row, w = run(current, log=True)
    if w.sum() == 0:
        w = np.ones(len(cells))
    out = dict(current=dict(depots=[cells[d] for d in current], cost=run_fleet.pmedian_cost(D, w, current), **cur_row),
               weights=w.tolist(), cells=cells, options=[])
    for p in range(1, int(payload.get("max_depots", 3)) + 1):
        best, cost = run_fleet.anneal(D, w, p, iters=3000)
        row, _ = run(best)
        out["options"].append(dict(p=p, depots=[cells[d] for d in best], cost=cost,
                                   saved_km_per_day=round(cur_row["van_km_per_day"] - row["van_km_per_day"], 1),
                                   saved_rub_per_day=round(row["profit_per_day"] - cur_row["profit_per_day"]), **row))
    out["seconds"] = round(time.time() - t0, 1)
    return jsonable(out)


# ---------------------------------------------------------------- shared benchmark v2
V2_DIR = os.path.join(ROOT, "benchmarks_v2")
_V2 = {}


def _v2():
    """The official evaluator of the shared benchmark and our solver (loaded once per process)."""
    if not _V2:
        if not os.path.isfile(os.path.join(V2_DIR, "benchmark.py")):
            raise KeyError("benchmarks_v2/ not found: unpack benchmarks_v2.zip into the project folder")
        sys.path.insert(0, V2_DIR)
        sys.path.insert(0, os.path.join(ROOT, "shared_bench"))
        import benchmark as official                     # noqa: E402
        import solver_v2                                 # noqa: E402
        _V2.update(B=official, S=solver_v2)
    return _V2["B"], _V2["S"]


def v2_cases():
    with open(os.path.join(V2_DIR, "manifest.json"), encoding="utf-8") as f:
        m = json.load(f)
    return [{k: c[k] for k in ("id", "difficulty", "period", "stations", "trucks", "closures") if k in c}
            for c in m["cases"]]


def v2_case(case_id):
    if not all(ch.isalnum() or ch in "_-" for ch in case_id):
        raise KeyError("bad case id")
    p = os.path.join(V2_DIR, "cases", case_id + ".json")
    if not os.path.isfile(p):
        raise KeyError(f"no case {case_id}")
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def _v2_eval(B, case, sol):
    try:
        r = B.evaluate(case, sol)
        return {"ok": True, "complete": r["complete"], "unmet_target": r["unmet_target"],
                "distance_km": r["distance_km"], "makespan_minutes": r["makespan_minutes"],
                "vehicle_minutes": r["vehicle_minutes"], "reroute_count": r["reroute_count"],
                "routes": r["routes"], "solution": sol}
    except (ValueError, KeyError, TypeError) as e:
        return {"ok": False, "error": str(e), "solution": sol}


def v2_solve(payload):
    """{case_id | case, seed} -> greedy, ours (closures known), ours (closures announced live: re-plan / no re-plan)."""
    B, S = _v2()
    case = payload.get("case") or v2_case(payload["case_id"])
    B.validate_case(case)
    seed = int(payload.get("seed", case.get("seed", 0)))
    t = time.time()
    greedy = B.greedy(case)
    out = {"case": case, "greedy": _v2_eval(B, case, greedy)}
    sol, _ = S.solve_static(case, seed=seed)
    out["ours"] = _v2_eval(B, case, sol)
    if case["events"]:
        dyn, info = S.solve_dynamic(case, seed=seed)
        out["replan"] = _v2_eval(B, case, dyn)
        out["replan"]["replans"] = info["replans"]
        blind, _ = S.solve_static({**case, "events": []}, seed=seed)
        out["no_replan"] = _v2_eval(B, case, blind)
        reroute, _ = S.solve_dynamic(case, seed=seed, replan=False)
        out["reroute"] = _v2_eval(B, case, reroute)
    out["seconds"] = round(time.time() - t, 1)
    return out


# ---------------------------------------------------------------- live mode (shared benchmark v2)
# One session = one case driven in real time in the browser. The browser keeps the clock; when a road
# closes (a click, or a closure of the case reaching its minute) it calls live_close with that minute,
# and the vans still on the road are re-planned. The browser replays current_solution with the
# closures so far through the visualizer's own copy of the official evaluator.
import threading                                        # noqa: E402

_LIVE = {}
_LIVE_LOCK = threading.Lock()
LIVE_BUDGET_S = {"morning": 1.5, "daytime": 1.5, "evening": 1.5, "night": 4.5}   # at night: 3x longer


def _live_reply(sess, extra=None):
    run = sess["run"]
    return {"session_id": sess["id"], "solution": run.current_solution(), "closures": run.closures,
            "reroutes": run.reroutes, "stats": run.stats, "log": run.log, "planner": sess["planner"],
            "budget_s": sess["budget_s"], "vans_on_road": len(run.active), **(extra or {})}


def live_start(payload):
    _, S = _v2()
    case = payload.get("case") or v2_case(payload["case_id"])
    _V2["B"].validate_case(case)
    planner = payload.get("planner", "ga")
    if planner not in ("ga", "sa"):
        raise ValueError("planner must be ga or sa")
    budget = LIVE_BUDGET_S.get(case["period"], 1.5) * float(payload.get("budget_scale", 1.0))
    run = S.DynamicRun(case, seed=int(payload.get("seed", case.get("seed", 0))), planner=planner,
                       time_limit=budget, first_time_limit=2 * budget)
    sid = uuid.uuid4().hex[:10]
    sess = {"id": sid, "run": run, "case": case, "planner": planner, "budget_s": budget,
            "lock": threading.Lock(), "created": time.time()}
    with _LIVE_LOCK:
        _LIVE[sid] = sess
        for old in sorted(_LIVE, key=lambda k: _LIVE[k]["created"])[:-20]:   # keep the 20 newest
            _LIVE.pop(old, None)
    return _live_reply(sess)


def _live(sid):
    sess = _LIVE.get(sid)
    if not sess:
        raise KeyError("no such live session")
    return sess


def live_close(sid, payload):
    sess = _live(sid)
    edge_ids = list(dict.fromkeys(payload["edge_ids"]))
    known = {e["id"] for e in sess["case"]["edges"]}
    if not edge_ids or any(e not in known for e in edge_ids):
        raise ValueError("unknown edge id")
    minute = float(payload["at_minute"])
    with sess["lock"]:
        run = sess["run"]
        if run.closures and minute < run.closures[-1]["at_minute"] - 1e-9:
            raise ValueError("closures must come in time order")
        new = run.announce(edge_ids, max(minute, 1e-3))
        return _live_reply(sess, {"new_reroutes": new})


def live_state(sid):
    sess = _live(sid)
    with sess["lock"]:
        return _live_reply(sess)


def live_finish(sid):
    """Drive the rest, then check the whole trip with the official benchmark.py and the real closure times."""
    sess = _live(sid)
    with sess["lock"]:
        run = sess["run"]
        sol = run.finish()
        case = sess["case"]
        events = [{"at_minute": c["at_minute"], "edge_ids": c["edge_ids"]} for c in run.closures
                  if 0 < c["at_minute"] < case["deadline_minutes"]]
        res = _v2_eval(_V2["B"], {**case, "events": events}, sol)
        res.pop("routes", None)
        return {"session_id": sid, "solution": sol, "reroutes": {"reroutes": run.reroutes},
                "closures": run.closures, "evaluation": res, "log": run.log}


# ---------------------------------------------------------------- live van operation on the city map (app.html)
# The full city simulation (all agent features) runs up to the chosen operation (day, hour) and is frozen
# there: the world and the agent are copied at the moment the vans leave. The browser then drives that
# operation in real time. When a road block is announced (a click, the random-accident button, or an
# incident of the map reaching its minute), the operation is replayed from the frozen state with all
# announcements so far: the vans drive until each announcement, the ones on the road stop at the block
# they are in, and the agent re-plans the rest (A*/UCS paths on the new graph, exact search or GA for the
# order; at night the GA gets 3x more generations). The replay is deterministic, so what has already been
# driven does not change.
import copy                                             # noqa: E402

_CITY_LIVE = {}
_CAPTURE_LOCK = threading.Lock()


class _Frozen(Exception):
    pass


def _freeze_op(sc, agent, day, hour):
    """Run the city simulation until the van operation of (day, hour) and return copies of the world,
    the agent and that operation's inputs."""
    box = {}
    orig = bench.World.run_op

    def hook(self, op, routes, h, policy=None, incident=None, obs=None):
        if policy is not None and obs is not None and int(obs.get("day", -1)) == day and int(h) == hour:
            box.update(world=copy.deepcopy(self), policy=copy.deepcopy(policy), op=dict(op),
                       routes=copy.deepcopy(routes), hour=int(h), obs=obs, incident=incident)
            raise _Frozen
        return orig(self, op, routes, h, policy=policy, incident=incident, obs=obs)

    with _CAPTURE_LOCK:
        bench.World.run_op = hook
        try:
            bench.evaluate(dict(sc, days=day + 1), agent, verbose=False)
        except _Frozen:
            pass
        finally:
            bench.World.run_op = orig
    if not box:
        raise ValueError(f"no van operation at {hour:02d}:00 on day {day} (night trips run on Fri/Sat only)")
    return box


def _leg_cells(roads, blocked, leg, start_min):
    """A* path of one leg and the minute the van enters each block (scaled to the leg's time)."""
    a, b = int(leg["from_zone"]), int(leg["zone"])
    if a == b:
        cell = list(roads.cells[a])
        return [cell, cell], [leg["depart_min"], leg["arrive_min"]]
    hour = (start_min + int(leg["depart_min"])) // 60
    cells = roads.path(a, b, hour, tuple(blocked))
    if not cells:
        return [list(roads.cells[a]), list(roads.cells[b])], [leg["depart_min"], leg["arrive_min"]]
    f = roads.hour_factor[int(hour) % 24]
    cum = [0.0]
    for (r1, c1), (r2, c2) in zip(cells, cells[1:]):
        step = roads.cell_km * (1.4 if r1 != r2 and c1 != c2 else 1.0)
        cum.append(cum[-1] + roads._edge_min((r1, c1), (r2, c2), step, f))
    span = leg["arrive_min"] - leg["depart_min"]
    k = span / cum[-1] if cum[-1] > 0 else 0.0
    return cells, [round(leg["depart_min"] + x * k, 2) for x in cum]


def _city_live_compute(sess):
    w = copy.deepcopy(sess["world"])
    p = copy.deepcopy(sess["policy"])
    p.night_boost = True
    p.replans = []
    t0 = time.time()
    res = w.run_op_live(sess["op"], copy.deepcopy(sess["routes"]), sess["hour"], policy=p,
                        incidents=sess["incidents"], obs=sess["obs"])
    seconds = round(time.time() - t0, 2)
    start = sess["hour"] * 60
    base_blocked = [tuple(c) for c in sess["world"].blocked]
    for sh in res["sheets"]:
        for leg in sh["legs"]:
            active = base_blocked + [tuple(c) for inc in sess["incidents"] if float(inc["minute"]) <= leg["depart_min"]
                                     for c in inc["cells"]]
            leg["cells"], leg["times"] = _leg_cells(w.roads, active, leg, start)
    return jsonable(dict(session_id=sess["id"], day=sess["day"], hour=sess["hour"], op=sess["op"],
                         sheets=res["sheets"], km=round(res["km"], 2), moved=res["moved"],
                         makespan_min=res["makespan_min"], violations=res["violations"],
                         incidents=res.get("incidents", []), announced=sess["incidents"],
                         replans=p.replans, compute_s=seconds, scheduled=sess["scheduled"],
                         blocked=[list(c) for c in base_blocked], zones=[list(c) for c in w.roads.cells],
                         depots=list(w.depots), date=sess["date"]))


def city_live_start(payload):
    """payload = the /api/simulate payload + {day, hour}: freeze the simulation at that van operation."""
    map_id = payload.get("map_id")
    spec = payload.get("map") or get_map(map_id)
    errs = ms.validate_map(spec)
    if errs:
        raise ValueError("; ".join(errs))
    spec = _spec_with_feedback(spec, map_id if map_id and map_id not in BUILTIN else None)
    sc = ms.build_custom(spec, seed=int(payload.get("seed", 1)), overrides=payload.get("settings", {}))
    day, hour = int(payload.get("day", 0)), int(payload.get("hour", 8))
    if not 0 <= day < sc["days"]:
        raise ValueError(f"day must be 0..{sc['days'] - 1}")
    agent = _agent(payload.get("features", {}), payload.get("policy_kwargs", {}), payload.get("params", {}))
    t0 = time.time()
    box = _freeze_op(sc, agent, day, hour)
    inc = box["incident"]
    sid = uuid.uuid4().hex[:10]
    sess = dict(id=sid, day=day, hour=hour, op=box["op"], routes=box["routes"], world=box["world"],
                policy=box["policy"], obs=box["obs"], incidents=[], created=time.time(),
                scheduled=[dict(minute=int(inc["minute"]), cells=inc["cells"], name=inc.get("name", "ДТП"))] if inc else [],
                date=sc["calendar"][day]["date"], lock=threading.Lock())
    with _LIVE_LOCK:
        _CITY_LIVE[sid] = sess
        for old in sorted(_CITY_LIVE, key=lambda k: _CITY_LIVE[k]["created"])[:-10]:
            _CITY_LIVE.pop(old, None)
    out = _city_live_compute(sess)
    sess["last"] = out
    out["prepare_s"] = round(time.time() - t0, 1)
    return out


def _van_cells(last, minute):
    """Blocks a van occupies at this minute (standing at a stop, or the block it is driving through)."""
    out = set()
    for sh in (last or {}).get("sheets", []):
        for leg in sh["legs"]:
            if leg["depart_min"] <= minute <= leg["leave_min"]:
                ts, cs = leg["times"], leg["cells"]
                if minute >= leg["arrive_min"]:
                    out.add(tuple(cs[-1]))
                else:
                    for i in range(1, len(ts)):
                        if minute <= ts[i]:
                            out.update({tuple(cs[i - 1]), tuple(cs[i])})
                            break
    return out


def city_live_block(sid, payload):
    sess = _CITY_LIVE.get(sid)
    if not sess:
        raise KeyError("no such live session")
    cells = [[int(c[0]), int(c[1])] for c in payload["cells"]]
    roads = sess["world"].roads
    for r, c in cells:
        if not (0 <= r < roads.R and 0 <= c < roads.C) or not roads.passable[r, c]:
            raise ValueError(f"({r},{c}) is not a road")
        z = roads.index.get((r, c))
        if z is not None and z in sess["world"].depots:
            raise ValueError("a depot cannot be blocked")
    minute = float(payload["minute"])
    with sess["lock"]:
        busy = _van_cells(sess.get("last"), minute)
        for r, c in cells:
            if (r, c) in busy:
                raise ValueError(f"в квартале ({r},{c}) сейчас фургон — выберите другой")
        if sess["incidents"] and minute < sess["incidents"][-1]["minute"] - 1e-9:
            raise ValueError("announcements must come in time order")
        if not 0 <= minute <= sess["op"]["shift_min"]:
            raise ValueError("the minute must be within the shift")
        sess["incidents"].append(dict(minute=round(minute, 2), cells=cells, name=payload.get("name", "ДТП")))
        sess["last"] = _city_live_compute(sess)
        return sess["last"]
