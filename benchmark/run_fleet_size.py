"""How many scooters should the operator buy? Fleet-size advice for the `hard` city.

    python run_fleet_size.py        -> results/fleet_size.md, results/fleet_size.json

The same city, demand and vans; only the number of scooters changes (150 is the scenario's fleet), with the
current corner depot and with the 3 depots found by run_fleet.py (p-median). For each: our agent, 3 demand
seeds, evaluation days 8-28 as in the main experiment. The extra profit per added scooter per day is the
number an operator compares with the price of a scooter: payback in days = price / extra profit per scooter
per day. We do not assume a price.
"""
import json
import os
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "scooter_ai")]
SIZES = [150, 175, 200, 225]
SEEDS = [301, 302, 303]
DEPOTS = {"1 corner depot": None, "3 optimal depots": [48, 75, 101]}       # zones from results/fleet.json
EVAL_DAYS = range(7, 28)


def run(args):
    n, seed, dep = args
    import bench
    import make_scenarios
    from scooter_ai_policy import SmartAgent
    make_scenarios.LEVELS["hard"] = dict(make_scenarios.LEVELS["hard"], scooters=n)
    sc = make_scenarios.build("hard", seed)
    if DEPOTS[dep]:
        sc["city"]["depots"] = list(DEPOTS[dep])
        sc["city"]["depot"] = DEPOTS[dep][0]
    _, per_day, _ = bench.evaluate(sc, SmartAgent(), verbose=False)
    days = [per_day[d] for d in EVAL_DAYS]
    served = sum(d["served"] for d in days) / max(1, sum(d["requests"] for d in days))
    m = lambda k: st.mean(d[k] for d in days)  # noqa: E731
    return n, seed, dep, 100 * served, m("profit"), m("lost"), m("van_km"), m("revenue"), m("van_cost")


def main():
    jobs = [(n, s, d) for d in DEPOTS for n in SIZES for s in SEEDS]
    with ProcessPoolExecutor(12) as ex:
        res = list(ex.map(run, jobs))
    rows = []
    for d in DEPOTS:
        part = []
        for n in SIZES:
            r = [x for x in res if x[0] == n and x[2] == d]
            part.append(dict(depots=d, scooters=n, served=st.mean(x[3] for x in r), served_sd=st.stdev(x[3] for x in r),
                             profit=st.mean(x[4] for x in r), lost=st.mean(x[5] for x in r),
                             van_km=st.mean(x[6] for x in r), revenue=st.mean(x[7] for x in r),
                             van_cost=st.mean(x[8] for x in r)))
        for a, b in zip(part, part[1:]):
            b["extra_profit_per_scooter_day"] = (b["profit"] - a["profit"]) / (b["scooters"] - a["scooters"])
        rows += part
    out = os.path.join(HERE, "results")
    json.dump(rows, open(os.path.join(out, "fleet_size.json"), "w"), indent=1)
    L = ["# How many scooters to buy (`hard`, our agent, 3 demand seeds, days 8-28)\n",
         "Same city, demand and vans; only the fleet size and the depots change. Extra profit per added scooter",
         "per day: compare it with the price of a scooter (payback in days = price / this number). Tariffs are",
         "illustrative; the price of scooters and of depots is not included.\n",
         "| Depots | Scooters | Served % | Lost requests / day | Van km / day | Revenue / day, ₽ | Van cost / day, ₽ | Profit / day, ₽ | Extra profit per added scooter, ₽/day |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        extra = r.get("extra_profit_per_scooter_day")
        L.append(f"| {r['depots']} | {r['scooters']} | {r['served']:.1f} ± {r['served_sd']:.1f} | {r['lost']:.0f} | "
                 f"{r['van_km']:.0f} | {r['revenue']:,.0f} | {r['van_cost']:,.0f} | {r['profit']:,.0f} | "
                 f"{'—' if extra is None else f'{extra:+.0f}'} |")
    open(os.path.join(out, "fleet_size.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
