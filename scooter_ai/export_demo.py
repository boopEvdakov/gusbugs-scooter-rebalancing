"""Export data for the interactive demo page (docs/index.html) from the shared benchmark
evaluator: the 'hard' scenario (seed 301) for 'no rebalancing' and our agent.

    python export_demo.py        -> ../docs/data.json + data.js   (~2-3 min)
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "benchmark"))
import bench                                                        # noqa: E402
import make_scenarios                                               # noqa: E402
from city import SLOT_HOURS, effective_dow                          # noqa: E402
from main import HOTSPOT_DAY, HOTSPOTS, LEVEL, make_policy          # noqa: E402
from routing import OPTIMIZERS, simulated_annealing                 # noqa: E402

SEED = 301
OUT = os.path.join(os.path.dirname(HERE), "docs", "data.json")
MAX_ARCS = 30          # trips drawn per hour
SUMMARY = os.path.join(HERE, "results", "summary.json")


def _load(name):
    p = os.path.join(os.path.dirname(HERE), "benchmark", "results", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def simulate(name):
    sc = make_scenarios.build(LEVEL, SEED)
    pol = make_policy(name)
    s, per_day, log = bench.evaluate(sc, pol, log_days=range(sc["days"]), verbose=False)
    return name, s, per_day, log, pol


def path_key(city, cache, a, b):
    k = f"{a}-{b}"
    if k not in cache and a != b:
        cache[k] = [[int(r), int(c)] for r, c in city.road_path(a, b)]
    return k


def pack_routes(city, cache, routes, depot):
    rs = []
    for ev in routes:
        stops = [[depot, 0]] + [[int(z), int(q)] for z, q in ev] + [[depot, 0]]
        zs = [z for z, _ in stops]
        rs.append(dict(stops=stops, paths=[path_key(city, cache, a, b) for a, b in zip(zs[:-1], zs[1:]) if a != b]))
    return rs


def pack_policy(city, sc, per_day, log, pol, cache):
    rng = np.random.default_rng(0)
    Z, depot = city.Z, sc["city"]["depot"]
    hours, ops = [], []
    for d in range(sc["days"]):
        dl = log[d]
        req = np.zeros(24, int)
        for h in np.array(sc["truth"]["requests"][d], int).reshape(-1, 5)[:, 0]:
            req[h] += 1
        lost = np.zeros((24, Z), int)
        for h, _, z in dl["lost"]:
            lost[h, z] += 1
        trips = np.array([[t["hour"], t["origin"], t["dest"]] for t in dl["trips"]], int).reshape(-1, 3)
        for h in range(24):
            t = trips[trips[:, 0] == h]
            if len(t) > MAX_ARCS:
                t = t[rng.choice(len(t), MAX_ARCS, replace=False)]
            row = dict(s=dl["supply"][h], l=lost[h].tolist(), req=int(req[h]), lost=int(lost[h].sum()),
                       dep=int(dl["depot"][h]), t=t[:, 1:].tolist())
            ex = getattr(pol, "explorers", {}).get((d, h))
            if ex is not None:
                row["e"] = [[int(z), int(ex[z])] for z in np.flatnonzero(ex)]
            hours.append(row)
        for o in dl["ops"]:
            if o["routes"]:
                ops.append(dict(d=d, h=o["hour"], op=o["op"], km=round(float(o["km"]), 1),
                                routes=pack_routes(city, cache, o["routes"], depot)))
    metrics = []
    for m in per_day:
        m = {k: v for k, v in m.items() if k != "lost_hz"}
        m["util_min"] = m["ride_min_per_scooter"]
        metrics.append(m)
    closed = [log[d]["closed"] for d in range(sc["days"])]
    return dict(hours=hours, ops=ops, metrics=metrics, closed=closed)


def ga_demo(city, problems, cache):
    """Re-run simulated annealing on the biggest rebalancing task (pick-up & delivery) and keep every improvement."""
    prob = problems.get("morning") or problems["day"]
    trace = []
    simulated_annealing(prob, np.random.default_rng(3), iters=3200, trace=trace)
    frames, last = [], None

    def pack(perm):
        routes, km, done = prob.decode(perm)
        rs = []
        for route in routes:
            zs = [int(z) for z, _ in route]
            rs.append(dict(stops=[[int(z), int(q)] for z, q in route],
                           paths=[path_key(city, cache, a, b) for a, b in zip(zs[:-1], zs[1:]) if a != b]))
        return rs, round(float(km), 1), int(prob.unserved(done))

    g_perm, g_cost, _ = OPTIMIZERS["greedy"](prob)
    rs, km, un = pack(g_perm)
    frames.append(dict(gen=0, fit=round(float(g_cost), 1), mean=None, km=km, unserved=un, routes=rs))
    curve = []
    for gen, perm, best, mean in trace:
        curve.append([gen, round(best, 1), round(mean, 1)])
        if last is None or best < last - 1e-9:
            rs, km, un = pack(perm)
            frames.append(dict(gen=gen, fit=round(best, 1), mean=round(mean, 1), km=km, unserved=un, routes=rs))
            last = best
    others = {n: round(float(OPTIMIZERS[n](prob, np.random.default_rng(3))[1]), 1)
              for n in ["GA+PMX", "Ant System", "Tabu"]}
    return dict(tasks=[[int(z), int(q)] for z, q in zip(prob.zone, prob.qty)], cap=prob.cap, vans=prob.n_vans,
                shift=prob.shift, frames=frames, curve=curve, greedy=round(float(g_cost), 1), others=others)


def main():
    with ProcessPoolExecutor(2) as ex:
        runs = {r[0]: r[1:] for r in ex.map(simulate, ["no rebalancing", "smart (NN+ACO+UCB)"])}
    city = make_scenarios.make_city(LEVEL)[0]
    sc = make_scenarios.build(LEVEL, SEED)
    cache = {}
    _, pd_none, log_none, pol_none = runs["no rebalancing"]
    _, pd_smart, log_smart, agent = runs["smart (NN+ACO+UCB)"]
    p = agent.pol

    nn = dict(pred=[], truth=[], dow=[])
    for d in range(35, 42):                                     # an ordinary week (11-17 Jan)
        P = p.model.predict(d, list(range(24)))
        T = np.stack([city.origin_rates(d, h) for h in range(24)], 1)
        nn["pred"].append(np.round(P.T, 2).tolist())
        nn["truth"].append(np.round(T.T, 2).tolist())
        nn["dow"].append(int(effective_dow(d, 12)))

    pher = {}
    for slot in range(4):
        for wk in (0, 1):
            fl = p.flow
            tau = np.maximum(fl.tau[slot, wk] - fl.tau0, 0)
            np.fill_diagonal(tau, 0)
            o, dd, w = fl.corridors(slot, wk, k=40)
            out = {}
            for z in range(city.Z):
                row = tau[z]
                if row.sum() <= 0:
                    continue
                top = np.argsort(row)[::-1][:6]
                out[int(z)] = [[int(t), round(float(row[t] / row.sum()), 3)] for t in top if row[t] > 0]
            pher[f"{slot}-{wk}"] = dict(top=[[int(a), int(b), round(float(x), 2)] for a, b, x in zip(o, dd, w) if a != b],
                                        dep=np.round(fl.rho * tau.sum(1), 2).tolist(),
                                        arr=np.round(fl.rho * tau.sum(0), 2).tolist(), out=out)

    data = dict(
        city=dict(size=city.size, cells=[[int(r), int(c)] for r, c in city.cells],
                  type=city.ztype.tolist(), depot=int(city.depot),
                  water=[[int(r), int(c)] for r in range(city.size) for c in range(city.size) if city.water[r, c]],
                  bridges=[[r, city.river_col[r]] for r in range(city.size) if not city.water[r, city.river_col[r]]],
                  hotspots=[int(city.cell_index[h]) for h in HOTSPOTS], hotspotDay=HOTSPOT_DAY, slotHours=SLOT_HOURS),
        days=sc["days"], fleet=sc["fleet"]["n_scooters"], economics=sc["economics"],
        dows=[c["dow"] for c in sc["calendar"]],
        calendar=[dict(date=c["date"], dow=c["dow"], kind=c["kind"]) for c in sc["calendar"]],
        events=[{k: v for k, v in e.items() if k != "road_km"} for e in sc["events"]],
        sensitive=sc.get("sensitive", []),
        features=_load("features.json"), fleet_study=_load("fleet.json"),
        alerts=p.monitor.alerts,
        rules=[[d, h, r] for d, h, r in (p.rules.log if p.rules else [])],
        summary=json.load(open(SUMMARY, encoding="utf-8")) if os.path.exists(SUMMARY) else None,
        none=pack_policy(city, sc, pd_none, log_none, pol_none, cache),
        smart=pack_policy(city, sc, pd_smart, log_smart, agent, cache),
        eps=[[int(d), round(float(e), 3)] for d, e in p.eps_hist],
        reheats=[int(d) for d in p.reheats],
        surprise=[[int(d), round(float(x), 2)] for d, x in p.surprise_hist],
        nn=nn, pheromone=pher, ga=ga_demo(city, agent.problems, cache))
    data["paths"] = cache
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), default=float)
    with open(OUT[:-5] + ".js", "w", encoding="utf-8") as f:     # works when opened from disk (file://)
        f.write("window.DEMO_DATA = ")
        json.dump(data, f, separators=(",", ":"), default=float)
        f.write(";\n")
    print(f"wrote docs/data.json: {os.path.getsize(OUT) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
