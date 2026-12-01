"""Run the whole experiment on the shared benchmark evaluator (one world model for
everything): the 'hard' scenario (4 weeks, New Year holidays, new hotspots, road closures,
a construction site, a concert) for every strategy and 3 demand seeds. Evaluates the neural
network, benchmarks the van-routing optimizers, draws figures, writes results/summary.md.

    python main.py            (about 5-10 minutes on a laptop)
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "benchmark"))
import bench                                                     # noqa: E402
import make_scenarios                                            # noqa: E402
from demand_nn import LinearModel                                # noqa: E402
from routing import OPTIMIZERS                                   # noqa: E402
from scooter_ai_policy import SmartAgent                         # noqa: E402

LEVEL = "hard"
SEEDS = [int(s) for s in os.environ.get("SEEDS", "301,302,303").split(",")]
OUT = os.path.join(HERE, "results")
HOTSPOTS = make_scenarios.LEVELS[LEVEL]["hotspots"]
HOTSPOT_DAY = make_scenarios.LEVELS[LEVEL]["hotspot_day"]
HOLIDAY_WINDOW = list(range(22, 28))       # 29 Dec - 3 Jan
EVAL_DAYS = list(range(7, 28))

POLICIES = {   # name: (kind, settings)
    "no rebalancing": ("NoRebalance", {}),
    "naive history (censored)": ("naive", {}),
    "static map layout": ("StaticMapLayout", {}),
    "smart, greedy van routes": ("smart", dict(method="greedy")),
    "smart, no exploration": ("smart", dict(policy_kwargs=dict(explore=False))),
    "smart, constant eps=5%": ("smart", dict(policy_kwargs=dict(eps_start=0.05, eps_min=0.05, warm_days=0, reheat=1e9))),
    "smart v2 (no adaptive ACO / idle explore / rules)": ("smart", dict(policy_kwargs=dict(aco_w=0.0, idle_explore=False, holiday_rules=False))),
    "smart, no holiday rules": ("smart", dict(policy_kwargs=dict(holiday_rules=False))),
    "smart, ignores city events": ("smart", dict(event_aware=False)),
    "smart, ignores quiet zones": ("smart", dict(policy_kwargs=dict(quiet_aware=False))),
    "smart, no rider bonuses": ("smart", dict(policy_kwargs=dict(incentives=False))),
    "smart (NN+ACO+UCB)": ("smart", {}),
}
PLOT_POLICIES = ["no rebalancing", "naive history (censored)", "static map layout",
                 "smart, ignores city events", "smart (NN+ACO+UCB)"]


class NaiveHistory(bench.NoRebalance):
    """Put charged scooters where trips were OBSERVED so far. Trips are only observed where
    scooters stood (censoring), so this policy feeds on its own decisions."""

    def reset(self, scenario):
        super().reset(scenario)
        self.hist = np.zeros(len(scenario["city"]["zones"]))

    def deploy(self, obs, charged_ids, op):
        w = self.hist if self.hist.sum() else np.array([sum(z["poi"]) for z in self.sc["city"]["zones"]])
        counts = np.floor(len(charged_ids) * w / w.sum()).astype(int)
        counts[np.argsort(-w)[: len(charged_ids) - counts.sum()]] += 1
        return bench.depot_routes(self.sc, counts, op, obs)

    def end_of_day(self, day_log):
        for t in day_log["trips"]:
            self.hist[t["origin"]] += 1


def make_policy(name):
    kind, cfg = POLICIES[name]
    if kind == "NoRebalance":
        return bench.NoRebalance()
    if kind == "StaticMapLayout":
        return bench.StaticMapLayout()
    if kind == "naive":
        return NaiveHistory()
    a = SmartAgent()
    for k, v in cfg.items():
        setattr(a, k, v)
    return a


def make_city():
    return make_scenarios.make_city(LEVEL)[0]


def run_policy(args):
    name, seed = args
    sc = make_scenarios.build(LEVEL, seed)
    pol = make_policy(name)
    t0 = time.time()
    s, per_day, _ = bench.evaluate(sc, pol, verbose=False)
    Z, days = len(sc["city"]["zones"]), sc["days"]
    req = np.zeros((days, 24, Z), np.int16)
    lost = np.zeros((days, 24, Z), np.int16)
    for d in range(days):
        rows = np.array(sc["truth"]["requests"][d], int).reshape(-1, 5)
        np.add.at(req[d], (rows[:, 0], rows[:, 2]), 1)
        for h, z in per_day[d].pop("lost_hz"):
            lost[d, h, z] += 1
        per_day[d]["util_min"] = per_day[d]["ride_min_per_scooter"]
    out = dict(name=name, seed=seed, summary=s, metrics=per_day, req=req, lost=lost, seconds=time.time() - t0)
    if seed == SEEDS[0] and isinstance(pol, SmartAgent):
        out.update(policy=pol.pol, problems=pol.problems, last_routes=pol.last_routes)
    return out


# --------------------------------------------------------------------------- analysis
def nn_quality(city, model, day):
    """Network's demand map vs the hidden truth for all zones & hours (incl. zones without scooters)."""
    pred = model.predict(day, list(range(24)))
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
                costs.append(c), kms.append(km), uns.append(prob.unserved(done))
                if s == seeds[0]:
                    curves[(op, name)] = hist
            rows.append(dict(op=op, method=name, n_tasks=prob.n, fitness=float(np.mean(costs)),
                             km=float(np.mean(kms)), unserved=float(np.mean(uns)), seconds=float(np.mean(secs))))
    return rows, curves


def windows(sc):
    ev = [e for e in sc["events"] if e.get("temporary")]
    return sorted({d for e in ev for d in range(e["start_day"], e["end_day"] + 1)})


def policy_row(name, runs, city, events_days):
    hz = [city.cell_index[rc] for rc in HOTSPOTS]
    per_seed = []
    for r in runs:
        m = r["metrics"]
        sel = [m[d] for d in EVAL_DAYS]
        rate = lambda days: sum(m[d]["served"] for d in days) / max(1, sum(m[d]["requests"] for d in days))
        per_seed.append(dict(
            served_rate=rate(EVAL_DAYS),
            served_per_day=np.mean([x["served"] for x in sel]), lost_per_day=np.mean([x["lost"] for x in sel]),
            van_km_per_day=np.mean([x["van_km"] for x in sel]),
            ride_min_per_scooter=np.mean([x["util_min"] for x in sel]),
            profit_per_day=np.mean([x["profit"] for x in sel]),
            violations=sum(x["violations"] for x in sel),
            quiet_excess=np.mean([x["quiet_excess"] for x in sel]),
            incentives=np.mean([x["incentives_paid"] for x in sel]),
            hotspot_served_rate=float((r["req"][HOTSPOT_DAY:, :, hz].sum() - r["lost"][HOTSPOT_DAY:, :, hz].sum())
                                      / max(1, r["req"][HOTSPOT_DAY:, :, hz].sum())),
            holiday_served_rate=rate(HOLIDAY_WINDOW),
            holiday_van_km=np.mean([m[d]["van_km"] for d in HOLIDAY_WINDOW]),
            events_served_rate=rate([d for d in events_days if d in EVAL_DAYS])))
    row = dict(policy=name, seeds=len(runs))
    for k in per_seed[0]:
        v = [p[k] for p in per_seed]
        row[k] = float(np.mean(v))
        row[k + "_std"] = float(np.std(v))
    return row


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    jobs = [(n, s) for n in POLICIES for s in SEEDS]
    with ProcessPoolExecutor(max_workers=min(len(jobs), 10)) as ex:
        results = list(ex.map(run_policy, jobs))
    print(f"simulation done in {time.time() - t0:.0f}s")
    city = make_city()
    sc0 = make_scenarios.build(LEVEL, SEEDS[0])
    events_days = windows(sc0)
    by_name = {n: [r for r in results if r["name"] == n] for n in POLICIES}
    res = {n: next(r for r in rs if r["seed"] == SEEDS[0]) for n, rs in by_name.items()}
    smart = res["smart (NN+ACO+UCB)"]

    model = smart["policy"].model
    lin = LinearModel(city)
    lin.data, lin.mu, lin.sd = model.data, model.mu, model.sd
    lin.rec_rate, lin.rec_w = model.rec_rate, model.rec_w
    lin.train(epochs=60)
    test_day = 35                                                   # an ordinary Monday (11 Jan)
    nn_pred, true, r_nn, r2_nn = nn_quality(city, model, test_day)
    _, _, r_lin, r2_lin = nn_quality(city, lin, test_day)
    nn_sat, true_sat, r_sat, r2_sat = nn_quality(city, model, test_day + 5)
    _, _, r_noexp, r2_noexp = nn_quality(city, res["smart, no exploration"]["policy"].model, test_day)

    print("routing benchmark ...")
    bench_rows, curves = routing_benchmark(smart["problems"])
    table = [policy_row(n, by_name[n], city, events_days) for n in POLICIES]
    summary = dict(level=LEVEL, seeds=SEEDS, policies=table, routing=bench_rows,
                   nn=dict(mlp_corr=r_nn, mlp_r2=r2_nn, perceptron_corr=r_lin, perceptron_r2=r2_lin,
                           mlp_saturday_corr=r_sat, mlp_saturday_r2=r2_sat,
                           mlp_trained_without_exploration_r2=r2_noexp, mlp_trained_without_exploration_corr=r_noexp),
                   exploration=dict(eps=smart["policy"].eps_hist, nn_err=smart["policy"].err_hist,
                                    surprise=smart["policy"].surprise_hist, reheats=smart["policy"].reheats),
                   alerts=smart["policy"].monitor.alerts,
                   rules_fired=smart["policy"].rules.log if smart["policy"].rules else [],
                   events=[{k: v for k, v in e.items() if k != "road_km"} for e in sc0["events"]])
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1, default=float)

    import plots
    plots.make_all(city, res, PLOT_POLICIES, summary, curves, nn_pred, true, nn_sat, true_sat,
                   HOTSPOTS, HOTSPOT_DAY, OUT)
    write_markdown(summary, OUT)
    for r in table:
        print(f"{r['policy']:55s} {100 * r['served_rate']:5.1f} +- {100 * r['served_rate_std']:.1f}  "
              f"profit {r['profit_per_day']:9,.0f}  viol {r['violations']:.1f}")
    print(f"total {time.time() - t0:.0f}s")


def write_markdown(s, out):
    pm = lambda r, k, f=100, d=1: f"{f * r[k]:.{d}f} ± {f * r[k + '_std']:.{d}f}"
    L = ["# Results\n",
         f"Scenario `{s['level']}` of the shared benchmark (4 weeks, 7 Dec 2026 - 3 Jan 2027: holidays, 3 new hotspots, "
         f"2 bridge closures, a construction site, a concert). Every strategy runs on the same benchmark evaluator, "
         f"mean ± std over demand seeds {s['seeds']}, evaluation days 8-28.\n",
         "| Policy | Served % | Served / day | Lost / day | Van km / day | Ride min / scooter / day | Profit / day, ₽ | "
         "New hotspots, % | During events, % | Holidays, % | Holidays van km | Quiet-zone excess | Bonuses ₽/day | Violations |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in s["policies"]:
        L.append(f"| {r['policy']} | {pm(r, 'served_rate')} | {r['served_per_day']:.0f} | {r['lost_per_day']:.0f} | "
                 f"{r['van_km_per_day']:.0f} | {r['ride_min_per_scooter']:.1f} | {pm(r, 'profit_per_day', 1, 0)} | "
                 f"{pm(r, 'hotspot_served_rate')} | {pm(r, 'events_served_rate')} | {pm(r, 'holiday_served_rate')} | "
                 f"{r['holiday_van_km']:.0f} | {r['quiet_excess']:.0f} | {r['incentives']:.0f} | {r['violations']:.1f} |")
    n = s["nn"]
    L += ["\n## Demand network vs hidden truth (all zones x 24 h, unseen ordinary week)\n",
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
    L.append("City events: " + "; ".join(f"{e['name']} (days {e['start_day']}-{e['end_day']})" for e in s["events"]) + "\n")
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


if __name__ == "__main__":
    main()
