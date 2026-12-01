"""Run the whole experiment: simulate 4 weeks for every policy, evaluate the neural
network, benchmark the van-routing optimizers, draw figures, write results/summary.md.

    python main.py            (about 3-6 minutes on a laptop)
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from city import City, slot_of                                   # noqa: E402
from demand_nn import DemandModel, LinearModel                   # noqa: E402
from planner import NoRebalance, SmartPolicy, StaticMapPolicy, StaticPolicy   # noqa: E402
from routing import OPTIMIZERS, Router                           # noqa: E402
from simulator import Simulator                                  # noqa: E402

DAYS = int(os.environ.get("DAYS", 28))
HOTSPOTS, HOTSPOT_DAY = [(1, 9), (9, 1), (0, 5)], 15   # new places open on day 15 (unknown to the map)
N_SCOOTERS = 400
SEED = 1
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

POLICIES = ["no rebalancing", "naive history (censored)", "static map layout", "smart, no exploration",
            "smart, constant eps=5%", "smart v2 (no adaptive ACO / idle explore / rules)",
            "smart, no holiday rules", "smart (NN+ACO+UCB)"]
HOLIDAY_WINDOW = list(range(22, 28))     # 29 Dec - 3 Jan: pre-holiday days + New Year holidays


def make_city():
    city = City(demand_scale=0.6)
    city.events = [dict(zone=city.cell_index[rc], start=HOTSPOT_DAY, amp=1.6, attract=1.5)
                   for rc in HOTSPOTS]
    return city


def make_policy(name, city):
    if name == "no rebalancing":
        return NoRebalance()
    if name == "naive history (censored)":
        return StaticPolicy()
    if name == "static map layout":
        return StaticMapPolicy()
    if name == "smart, no exploration":
        return SmartPolicy(city, DemandModel(city), explore=False, name=name)
    if name == "smart v2 (no adaptive ACO / idle explore / rules)":
        return SmartPolicy(city, DemandModel(city), aco_w=0.0, idle_explore=False,
                           holiday_rules=False, name=name)
    if name == "smart, no holiday rules":
        return SmartPolicy(city, DemandModel(city), holiday_rules=False, name=name)
    if name == "smart, constant eps=5%":
        return SmartPolicy(city, DemandModel(city), eps_start=0.05, eps_min=0.05,
                           warm_days=0, reheat=1e9, name=name)
    return SmartPolicy(city, DemandModel(city), name=name)


def run_policy(name, days=DAYS, method="GA+PMX", overrides=None):
    city = make_city()
    router = Router(city.road_km, city.depot, method=method, seed=SEED)
    sim = Simulator(city, router, n_scooters=N_SCOOTERS, seed=SEED)
    pol = make_policy(name, city)
    for k, v in (overrides or {}).items():
        setattr(pol, k, v)
    metrics = []
    t0 = time.time()
    for d in range(days):
        sim.run_day(d, pol)
        metrics.append(sim.day_metrics(d))
    keep = {}
    for op, prob in router.log:          # keep the biggest instance of each operation
        if op not in keep or prob.n > keep[op].n:
            keep[op] = prob
    router.log = []
    return dict(name=name, metrics=metrics, seconds=time.time() - t0,
                obs=sim.obs[:days], req=sim.requests[:days], lost=sim.lost[:days],
                supply=sim.supply[:days], trips=sim.trips[:days], policy=pol,
                problems=keep, last_routes=router.last_routes)


# --------------------------------------------------------------------------- analysis
def nn_quality(city, model, day):
    """Compare the network's demand map with the hidden truth for all zones & hours,
    including zones where we had no scooters (= real generalization)."""
    pred = model.predict(day, list(range(24)))                     # (Z, 24)
    true = np.stack([city.origin_rates(day, h) for h in range(24)], 1)
    r = np.corrcoef(pred.ravel(), true.ravel())[0, 1]
    r2 = 1 - ((pred - true) ** 2).sum() / ((true - true.mean()) ** 2).sum()
    return pred, true, float(r), float(r2)


def routing_benchmark(problems, seeds=(0, 1, 2)):
    rows, curves = [], {}
    for op, prob in problems.items():
        for name, fn in OPTIMIZERS.items():
            costs, kms, uns, secs = [], [], [], []
            for s in seeds:
                t = time.time()
                perm, c, hist = fn(prob, np.random.default_rng(s))
                secs.append(time.time() - t)
                _, km, done = prob.decode(perm)
                costs.append(c)
                kms.append(km)
                uns.append(prob.unserved(done))
                if s == seeds[0]:
                    curves[(op, name)] = hist
            rows.append(dict(op=op, method=name, n_tasks=prob.n, fitness=float(np.mean(costs)),
                             km=float(np.mean(kms)), unserved=float(np.mean(uns)),
                             seconds=float(np.mean(secs))))
    return rows, curves


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=min(len(POLICIES), os.cpu_count() or 2)) as ex:
        results = list(ex.map(run_policy, POLICIES))
    print(f"simulation done in {time.time() - t0:.0f}s")
    res = {r["name"]: r for r in results}
    city = make_city()
    smart = res["smart (NN+ACO+UCB)"]

    # neural network vs single-layer perceptron, both trained on the smart policy's data
    model = smart["policy"].model
    lin = LinearModel(city)
    lin.data, lin.mu, lin.sd = model.data, model.mu, model.sd
    lin.rec_rate, lin.rec_w = model.rec_rate, model.rec_w
    lin.train(epochs=60)
    test_day = DAYS + 7                                              # unseen ordinary Monday (11 Jan)
    nn_pred, true, r_nn, r2_nn = nn_quality(city, model, test_day)
    _, _, r_lin, r2_lin = nn_quality(city, lin, test_day)
    nn_sat, true_sat, r_sat, r2_sat = nn_quality(city, model, test_day + 5)   # Saturday
    noexp_model = res["smart, no exploration"]["policy"].model
    _, _, r_noexp, r2_noexp = nn_quality(city, noexp_model, test_day)

    print("routing benchmark ...")
    bench, curves = routing_benchmark(smart["problems"])

    # ------------------------------------------------------------ tables
    evald = list(range(7, DAYS))
    table = []
    for name in POLICIES:
        m = res[name]["metrics"]
        sel = [m[d] for d in evald]
        hz = [city.cell_index[rc] for rc in HOTSPOTS]
        req = res[name]["req"][HOTSPOT_DAY:, :, hz].sum()
        lost = res[name]["lost"][HOTSPOT_DAY:, :, hz].sum()
        table.append(dict(
            policy=name,
            served_rate=float(np.sum([x["served"] for x in sel]) / np.sum([x["requests"] for x in sel])),
            served_per_day=float(np.mean([x["served"] for x in sel])),
            lost_per_day=float(np.mean([x["lost"] for x in sel])),
            van_km_per_day=float(np.mean([x["van_km"] for x in sel])),
            km_per_100_rides=float(100 * np.sum([x["van_km"] for x in sel]) / np.sum([x["served"] for x in sel])),
            ride_min_per_scooter=float(np.mean([x["util_min"] for x in sel])),
            hotspot_served_rate=float((req - lost) / max(req, 1)),
            holiday_served_rate=float(sum(m[d]["served"] for d in HOLIDAY_WINDOW if d < DAYS)
                                      / max(1, sum(m[d]["requests"] for d in HOLIDAY_WINDOW if d < DAYS))),
            holiday_van_km=float(np.mean([m[d]["van_km"] for d in HOLIDAY_WINDOW if d < DAYS] or [0])),
            sim_seconds=res[name]["seconds"]))

    summary = dict(policies=table, routing=bench,
                   nn=dict(mlp_corr=r_nn, mlp_r2=r2_nn, perceptron_corr=r_lin, perceptron_r2=r2_lin,
                           mlp_saturday_corr=r_sat, mlp_saturday_r2=r2_sat,
                           mlp_trained_without_exploration_r2=r2_noexp,
                           mlp_trained_without_exploration_corr=r_noexp),
                   exploration=dict(eps=smart["policy"].eps_hist, nn_err=smart["policy"].err_hist,
                                    surprise=smart["policy"].surprise_hist,
                                    reheats=smart["policy"].reheats),
                   alerts=smart["policy"].monitor.alerts,
                   rules_fired=smart["policy"].rules.log if smart["policy"].rules else [])
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1, default=float)

    import plots
    plots.make_all(city, res, POLICIES, summary, curves, nn_pred, true, nn_sat, true_sat,
                   HOTSPOTS, HOTSPOT_DAY, OUT)
    write_markdown(summary, OUT)
    print(json.dumps(table, indent=1))
    print(json.dumps(summary["nn"], indent=1))
    for r in bench:
        print(r)
    print(f"total {time.time() - t0:.0f}s")


def write_markdown(s, out):
    L = ["# Results\n", "Evaluation days 7-27 (after the first week). Same city, same random demand for every policy.\n",
         "| Policy | Served % | Served / day | Lost / day | Van km / day | Van km per 100 rides | Ride min / scooter / day | Served % at new hotspots | Holidays 29.12-3.01: served % | Holidays: van km / day |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in s["policies"]:
        L.append(f"| {r['policy']} | {100 * r['served_rate']:.1f} | {r['served_per_day']:.0f} | {r['lost_per_day']:.0f} | "
                 f"{r['van_km_per_day']:.0f} | {r['km_per_100_rides']:.1f} | {r['ride_min_per_scooter']:.1f} | "
                 f"{100 * r['hotspot_served_rate']:.1f} | {100 * r['holiday_served_rate']:.1f} | "
                 f"{r['holiday_van_km']:.0f} |")
    n = s["nn"]
    L += ["\n## Demand network vs hidden truth (all zones x 24 h, unseen day)\n",
          "| Model | corr | R^2 |", "|---|---|---|",
          f"| MLP (2 hidden layers) | {n['mlp_corr']:.3f} | {n['mlp_r2']:.3f} |",
          f"| single-layer perceptron | {n['perceptron_corr']:.3f} | {n['perceptron_r2']:.3f} |",
          f"| MLP, Saturday | {n['mlp_saturday_corr']:.3f} | {n['mlp_saturday_r2']:.3f} |",
          f"| MLP trained without exploration | {n['mlp_trained_without_exploration_corr']:.3f} | "
          f"{n['mlp_trained_without_exploration_r2']:.3f} |",
          "\n## Van routing with hard constraints (same decoder, 3 seeds)\n",
          "| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |", "|---|---|---|---|---|---|---|"]
    for r in s["routing"]:
        L.append(f"| {r['op']} | {r['n_tasks']} | {r['method']} | {r['fitness']:.1f} | {r['km']:.1f} | "
                 f"{r['unserved']:.1f} | {r['seconds']:.2f} |")
    L.append(f"\nExploration reheats (days): {s['exploration']['reheats']}\n")
    L.append(f"Shortage alerts raised: {len(s['alerts'])}\n")
    for a in s["alerts"][:15]:
        L.append(f"- day {a['day']}, slot {a['slot']}, {a['district']}: stock ran out in "
                 f"{100 * a['stockout']:.0f}% of zone-hours, ~{a['missing']} scooters missing")
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


if __name__ == "__main__":
    main()
