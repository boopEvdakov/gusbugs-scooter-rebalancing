"""Export simulation data for the interactive demo page (docs/index.html, GitHub Pages).

    python export_demo.py        -> ../docs/data.json   (~1-2 min)
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from city import SLOT_HOURS, date_of, day_kind, effective_dow                          # noqa: E402
from main import HOTSPOT_DAY, HOTSPOTS, N_SCOOTERS, SEED, make_city, make_policy   # noqa: E402
from routing import OPTIMIZERS, Router, genetic                     # noqa: E402
from simulator import Simulator                                     # noqa: E402

DAYS = 28
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "data.json")
MAX_ARCS = 30          # trips drawn per hour
SUMMARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "summary.json")


def simulate(name):
    city = make_city()
    router = Router(city.road_km, city.depot, seed=SEED)
    sim = Simulator(city, router, n_scooters=N_SCOOTERS, seed=SEED)
    pol = make_policy(name, city)
    for d in range(DAYS):
        sim.run_day(d, pol)
    return name, sim, pol, router


def path_key(city, cache, a, b):
    k = f"{a}-{b}"
    if k not in cache and a != b:
        cache[k] = [[int(r), int(c)] for r, c in city.road_path(a, b)]
    return k


def pack_policy(city, sim, router, cache, with_explorers):
    rng = np.random.default_rng(0)
    hours = []
    for d in range(DAYS):
        trips = sim.trips[d]
        for h in range(24):
            t = trips[trips[:, 0] == h]
            if len(t) > MAX_ARCS:
                t = t[rng.choice(len(t), MAX_ARCS, replace=False)]
            row = dict(s=sim.supply[d, h].tolist(), l=sim.lost[d, h].tolist(),
                       req=int(sim.requests[d, h].sum()), lost=int(sim.lost[d, h].sum()),
                       dep=int(sim.at_depot[d, h]), t=t[:, 1:].tolist())
            if with_explorers:
                e = sim.explorer_supply[d, h]
                row["e"] = [[int(z), int(e[z])] for z in np.flatnonzero(e)]
            hours.append(row)
    ops = []
    for d, h, op, routes, km in router.history:
        if d >= DAYS:
            continue
        rs = []
        for route in routes:
            zs = [int(z) for z, _ in route]
            rs.append(dict(stops=[[int(z), int(q)] for z, q in route],
                           paths=[path_key(city, cache, a, b) for a, b in zip(zs[:-1], zs[1:]) if a != b]))
        ops.append(dict(d=int(d), h=int(h), op=op, km=round(float(km), 1), routes=rs))
    metrics = [sim.day_metrics(d) for d in range(DAYS)]
    return dict(hours=hours, ops=ops, metrics=metrics)


def ga_demo(city, router, cache):
    """Re-run the GA on the biggest morning rebalancing task and keep every improvement."""
    cands = [p for op, p in router.log if op == "morning"]
    prob = max(cands, key=lambda p: p.n)
    trace = []
    genetic(prob, np.random.default_rng(3), pop=40, gens=80, trace=trace)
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
    tasks = [[int(z), int(q)] for z, q in zip(prob.zone, prob.qty)]
    others = {}
    for name in ["Ant System", "Sim. Annealing", "Tabu"]:
        others[name] = round(float(OPTIMIZERS[name](prob, np.random.default_rng(3))[1]), 1)
    return dict(tasks=tasks, cap=prob.cap, vans=prob.n_vans, shift=prob.shift, frames=frames,
                curve=curve, greedy=round(float(g_cost), 1), others=others)


def main():
    with ProcessPoolExecutor(2) as ex:
        runs = {n: (s, p, r) for n, s, p, r in ex.map(simulate, ["no rebalancing", "smart (NN+ACO+UCB)"])}
    city = make_city()
    cache = {}
    s_none, _, r_none = runs["no rebalancing"]
    s_smart, p_smart, r_smart = runs["smart (NN+ACO+UCB)"]

    model = p_smart.model
    nn = dict(pred=[], truth=[], dow=[])
    for d in range(35, 42):                                     # an ordinary week (11-17 Jan)
        P = model.predict(d, list(range(24)))                     # (Z, 24)
        T = np.stack([city.origin_rates(d, h) for h in range(24)], 1)
        nn["pred"].append(np.round(P.T, 2).tolist())              # [hour][zone]
        nn["truth"].append(np.round(T.T, 2).tolist())
        nn["dow"].append(int(effective_dow(d, 12)))

    pher = {}
    for slot in range(4):
        for wk in (0, 1):
            fl = p_smart.flow
            tau = np.maximum(fl.tau[slot, wk] - fl.tau0, 0)
            np.fill_diagonal(tau, 0)
            o, dd, w = fl.corridors(slot, wk, k=40)
            out = {}
            for z in range(city.Z):                     # where rides from zone z go (top 6, share)
                row = tau[z]
                if row.sum() <= 0:
                    continue
                top = np.argsort(row)[::-1][:6]
                out[int(z)] = [[int(t), round(float(row[t] / row.sum()), 3)] for t in top if row[t] > 0]
            pher[f"{slot}-{wk}"] = dict(
                top=[[int(a), int(b), round(float(x), 2)] for a, b, x in zip(o, dd, w) if a != b],
                dep=np.round(fl.rho * tau.sum(1), 2).tolist(),
                arr=np.round(fl.rho * tau.sum(0), 2).tolist(),
                out=out)

    data = dict(
        city=dict(size=city.size, cells=[[int(r), int(c)] for r, c in city.cells],
                  type=city.ztype.tolist(), depot=int(city.depot),
                  water=[[int(r), int(c)] for r in range(city.size) for c in range(city.size) if city.water[r, c]],
                  bridges=[[r, city.river_col[r]] for r in range(city.size) if not city.water[r, city.river_col[r]]],
                  hotspots=[int(city.cell_index[h]) for h in HOTSPOTS], hotspotDay=HOTSPOT_DAY,
                  slotHours=SLOT_HOURS),
        days=DAYS, fleet=N_SCOOTERS,
        dows=[int(effective_dow(d, 12)) for d in range(DAYS)],
        calendar=[dict(date=str(date_of(d)), dow=int(effective_dow(d, 12)), kind=day_kind(d)) for d in range(DAYS)],
        alerts=p_smart.monitor.alerts,
        rules=[[d, h, r] for d, h, r in (p_smart.rules.log if p_smart.rules else [])],
        summary=json.load(open(SUMMARY, encoding="utf-8")) if os.path.exists(SUMMARY) else None,
        none=pack_policy(city, s_none, r_none, cache, False),
        smart=pack_policy(city, s_smart, r_smart, cache, True),
        eps=[[int(d), round(float(e), 3)] for d, e in p_smart.eps_hist],
        reheats=[int(d) for d in p_smart.reheats],
        surprise=[[int(d), round(float(x), 2)] for d, x in p_smart.surprise_hist],
        nn=nn, pheromone=pher,
        ga=ga_demo(city, r_smart, cache),
    )
    data["paths"] = cache
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    # the same data as a script, so the page also works when opened from disk (file://)
    with open(OUT[:-5] + ".js", "w", encoding="utf-8") as f:
        f.write("window.DEMO_DATA = ")
        json.dump(data, f, separators=(",", ":"))
        f.write(";\n")
    print(f"wrote docs/data.json: {os.path.getsize(OUT) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
