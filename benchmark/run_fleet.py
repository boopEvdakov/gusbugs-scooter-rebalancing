"""The van fleet: where to put depots, how many people per van, how big the vans are.

1. Run our agent once (hard scenario) and count where vans stop (weights per zone).
2. Depot placement = p-median problem: choose p depot zones minimizing
       sum_z  w_z * min_d  road_km(d, z)
   solved with Simulated Annealing (Week 6) and checked against brute force (p = 1, 2, 3).
3. Full simulation with 1 (current corner depot), best 1, best 2 and best 3 depots.
4. Van size x crew grid: capacity 20 / 30 / 40, crew 1 / 2 (two people load faster, cost more).

    python run_fleet.py          -> results/fleet.json, results/fleet.md
"""
import copy
import itertools
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench                                                    # noqa: E402
import make_scenarios                                           # noqa: E402
from scooter_ai_policy import SmartAgent                        # noqa: E402

LEVEL, SEED = "hard", 301
_sc = {}


def base():
    if "sc" not in _sc:
        _sc["sc"] = make_scenarios.build(LEVEL, SEED)
    return _sc["sc"]


def simulate(cfg):
    sc = copy.deepcopy(base())
    sc["city"]["depots"] = cfg.get("depots", [sc["city"]["depot"]])
    sc["city"]["depot"] = sc["city"]["depots"][0]
    sc["vans"]["capacity"] = cfg.get("capacity", sc["vans"]["capacity"])
    for op in sc["vans"]["operations"]:
        op["crew"] = cfg.get("crew", 1)
    a = SmartAgent()
    s, per_day, log = bench.evaluate(sc, a, log_days=range(sc["days"]) if cfg.get("log") else (), verbose=False)
    out = dict(cfg={k: v for k, v in cfg.items() if k != "log"}, **{k: s[k] for k in
               ["served_rate", "van_km_per_day", "van_cost_per_day", "profit_per_day", "violations", "score"]})
    if cfg.get("log"):                                         # where do vans stop?
        w = np.zeros(len(sc["city"]["zones"]))
        for d in log.values():
            for o in d["ops"]:
                for r in o["routes"]:
                    ev = r["events"] if isinstance(r, dict) else r
                    for z, q in ev:
                        if q:
                            w[z] += 1
        out["weights"] = w.tolist()
    return out


def pmedian_cost(D, w, S):
    return float((w * D[list(S)].min(0)).sum())


def anneal(D, w, p, iters=4000, seed=0):
    rng = np.random.default_rng(seed)
    Z = len(w)
    S = list(rng.choice(Z, p, replace=False))
    c = pmedian_cost(D, w, S)
    best, bc = list(S), c
    T = 0.05 * c
    for _ in range(iters):
        T2 = list(S)
        i = rng.integers(p)
        near = np.argsort(D[S[i]])[1:12]                 # move one depot to a nearby zone (or anywhere)
        T2[i] = int(rng.choice(near) if rng.random() < 0.8 else rng.integers(Z))
        if len(set(T2)) < p:
            continue
        cc = pmedian_cost(D, w, T2)
        if cc < c or rng.random() < math.exp(-(cc - c) / max(T, 1e-9)):
            S, c = T2, cc
            if c < bc:
                best, bc = list(S), c
        T *= 0.999
    return sorted(int(x) for x in best), bc


def brute(D, w, p):
    Z = len(w)
    best, bc = None, 1e18
    for S in itertools.combinations(range(Z), p):
        c = (w * D[list(S)].min(0)).sum()
        if c < bc:
            best, bc = S, c
    return [int(x) for x in best], float(bc)


def main():
    sc = base()
    D = np.array(sc["city"]["road_km"])
    cur = sc["city"]["depot"]
    with ProcessPoolExecutor(10) as ex:
        ref = ex.submit(simulate, dict(log=True)).result()
        w = np.array(ref["weights"])
        place = {}
        for p in (1, 2, 3):
            s_sa, c_sa = anneal(D, w, p)
            s_bf, c_bf = brute(D, w, p)
            place[p] = dict(sa=s_sa, sa_cost=c_sa, brute=s_bf, brute_cost=c_bf)
        cfgs = [dict(depots=[cur], name="current corner depot")] + \
               [dict(depots=place[p]["sa"] if p > 1 else place[1]["sa"], name=f"best {p} depot(s)") for p in (1, 2, 3)] + \
               [dict(capacity=c, crew=k, name=f"capacity {c}, crew {k}") for c in (20, 30, 40) for k in (1, 2)]
        runs = list(ex.map(simulate, cfgs))
    cells = [(z["r"], z["c"]) for z in sc["city"]["zones"]]
    res = dict(level=LEVEL, seed=SEED, weights=w.tolist(), current=cur, placement=place,
               current_cost=pmedian_cost(D, w, [cur]), runs=runs, cells=cells,
               candidate_cost=[pmedian_cost(D, w, [z]) for z in range(len(w))])
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "results", "fleet.json"), "w"), indent=1, default=float)
    L = [f"# Van fleet: depots, crew, capacity (`{LEVEL}`, seed {SEED})\n",
         "## Depot placement (p-median over van stops, Simulated Annealing vs brute force)\n",
         "| Depots | SA solution (cells) | SA cost | Brute-force optimum | Optimum cost | Current corner cost |",
         "|---|---|---|---|---|---|"]
    for p, r in place.items():
        L.append(f"| {p} | {[cells[z] for z in r['sa']]} | {r['sa_cost']:.0f} | {[cells[z] for z in r['brute']]} | "
                 f"{r['brute_cost']:.0f} | {res['current_cost']:.0f} |")
    L += ["\n## Full simulation\n", "| Configuration | Served % | Van km/day | Van cost/day, ₽ | Profit/day, ₽ | Violations |",
          "|---|---|---|---|---|---|"]
    for r in runs:
        L.append(f"| {r['cfg']['name']} | {100 * r['served_rate']:.1f} | {r['van_km_per_day']:.0f} | "
                 f"{r['van_cost_per_day']:,.0f} | {r['profit_per_day']:,.0f} | {r['violations']} |")
    open(os.path.join(HERE, "results", "fleet.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
