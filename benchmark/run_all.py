"""Run every policy on every scenario and write results/results.md (+ .json).
Also keeps a full event log of one day (medium, day 9) for the step-by-step animation.

    python run_all.py
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench                                                    # noqa: E402

POLICIES = ["NoRebalance", "StaticMapLayout", "scooter_ai_policy:SmartAgentGreedyRoutes",
            "scooter_ai_policy:SmartAgentNoReplan", "scooter_ai_policy:SmartAgent"]
SCENARIOS = ["easy", "medium", "hard"]
LOG = ("medium", 8)


def job(args):
    scen, spec = args
    sc = json.load(open(os.path.join(HERE, "scenarios", f"{scen}.json"), encoding="utf-8"))
    log_days = [LOG[1]] if scen == LOG[0] else []
    s, per_day, log = bench.evaluate(sc, bench.load_policy(spec), log_days=log_days, verbose=False)
    s["policy"] = spec
    return s, per_day, log


def main():
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    jobs = [(s, p) for s in SCENARIOS for p in POLICIES]
    with ProcessPoolExecutor(min(len(jobs), os.cpu_count() or 2)) as ex:
        out = list(ex.map(job, jobs))
    rows = []
    for (scen, spec), (s, per_day, log) in zip(jobs, out):
        rows.append(dict(s, per_day=per_day))
        if log:
            name = spec.split(":")[-1]
            with open(os.path.join(HERE, "results", f"log_{scen}_day{LOG[1]}_{name}.json"), "w") as f:
                json.dump(log[LOG[1]], f, default=float)
        print(json.dumps({k: v for k, v in s.items()}, default=float))
    with open(os.path.join(HERE, "results", "results.json"), "w") as f:
        json.dump(rows, f, default=float, indent=1)
    names = {"NoRebalance": "NoRebalance (baseline)", "StaticMapLayout": "StaticMapLayout (baseline)",
             "scooter_ai_policy:SmartAgentGreedyRoutes": "Our agent, greedy van routes",
             "scooter_ai_policy:SmartAgentNoReplan": "Our agent, no re-planning after road incidents",
             "scooter_ai_policy:SmartAgent": "Our agent (NN + ACO + UCB + GA routes + re-planning)"}
    L = ["# Benchmark results\n",
         "score = 100 x served share - 0.02 x van km/day - 2 x violations/day - 0.02 x quiet-zone excess/day "
         "(higher is better). Total time = time to complete all tasks of an operation (the slowest van), mean "
         "over all operations with vans. Profit uses illustrative tariffs.\n"]
    for scen in SCENARIOS:
        L += [f"\n## {scen}\n", "| Policy | Served % | Van km/day | Violations | Total time, min (mean / worst) | "
              "Ride min/scooter/day | Profit/day, RUB | Score |", "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            if r["scenario"] == scen:
                L.append(f"| {names.get(r['policy'], r['policy'])} | {100 * r['served_rate']:.1f} | "
                         f"{r['van_km_per_day']:.0f} | {r['violations']} | {r['makespan_mean_min']:.0f} / {r['makespan_max_min']:.0f} | "
                         f"{r['ride_min_per_scooter_day']:.1f} | {r['profit_per_day']:,} | {r['score']:.2f} |")
    with open(os.path.join(HERE, "results", "results.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
