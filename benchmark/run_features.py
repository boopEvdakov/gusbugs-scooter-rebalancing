"""Feature "constructor": run our agent with every combination of its 7 features switched
on/off (2^7 = 128 runs) on the medium scenario and measure what each feature contributes.

Features: nn (demand network), aco (pheromone flows), explore (UCB explorers), sa (annealing van
routes vs greedy), events (uses city announcements), quiet (respects quiet zones), bonus
(discounts for parking in short zones).

Contribution of a feature = its Shapley value: the average gain from switching it on, over
all orders in which features can be added (game theory; fair when features interact).

    python run_features.py            -> results/features.json, results/features.md
"""
import itertools
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench                                                    # noqa: E402
import make_scenarios                                           # noqa: E402
from scooter_ai_policy import FEATURES, SmartAgent              # noqa: E402

LEVEL, SEED = "medium", 201
METRICS = ["served_rate", "profit_per_day", "van_km_per_day", "violations", "quiet_excess_per_day",
           "incentives_per_day", "score"]
_sc = {}


def job(mask):
    if "sc" not in _sc:
        _sc["sc"] = make_scenarios.build(LEVEL, SEED)
    a = SmartAgent()
    a.features = dict(zip(FEATURES, mask))
    s, per_day, _ = bench.evaluate(_sc["sc"], a, verbose=False)
    return dict(mask="".join(map(str, mask)), features=dict(zip(FEATURES, mask)), **{k: s[k] for k in METRICS})


def shapley(rows, metric):
    v = {r["mask"]: r[metric] for r in rows}
    n = len(FEATURES)
    out = {}
    for i, f in enumerate(FEATURES):
        phi = 0.0
        for mask in itertools.product([0, 1], repeat=n):
            if mask[i]:
                continue
            k = sum(mask)
            w = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
            on = list(mask)
            on[i] = 1
            phi += w * (v["".join(map(str, on))] - v["".join(map(str, mask))])
        out[f] = phi
    return out


def main():
    masks = list(itertools.product([0, 1], repeat=len(FEATURES)))
    masks.sort(key=lambda m: -m[FEATURES.index("sa")])           # slow annealing runs first
    with ProcessPoolExecutor(min(10, os.cpu_count() or 2)) as ex:
        rows = list(ex.map(job, masks, chunksize=1))
    rows.sort(key=lambda r: r["mask"])
    sh = {m: shapley(rows, m) for m in METRICS}
    all_on = next(r for r in rows if r["mask"] == "1" * len(FEATURES))
    all_off = next(r for r in rows if r["mask"] == "0" * len(FEATURES))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(dict(level=LEVEL, seed=SEED, features=FEATURES, rows=rows, shapley=sh),
              open(os.path.join(HERE, "results", "features.json"), "w"), indent=1, default=float)
    names = dict(nn="нейросеть спроса", aco="феромоны ACO", explore="разведка UCB", sa="маршруты (отжиг)",
                 events="учёт событий города", quiet="тихие зоны", bonus="бонусы клиентам")
    L = [f"# Feature constructor: 128 runs on `{LEVEL}` (seed {SEED})\n",
         f"All on: served {100 * all_on['served_rate']:.1f}%, profit {all_on['profit_per_day']:,.0f} ₽/day, "
         f"quiet-zone excess {all_on['quiet_excess_per_day']:.0f}, violations {all_on['violations']}.  "
         f"All off: served {100 * all_off['served_rate']:.1f}%, profit {all_off['profit_per_day']:,.0f} ₽/day, "
         f"quiet-zone excess {all_off['quiet_excess_per_day']:.0f}, violations {all_off['violations']}.\n",
         "Shapley value of each feature = its average contribution over all 128 combinations.\n",
         "| Feature | Served, p.p. | Profit, ₽/day | Van km/day | Violations | Quiet-zone excess, scooter-h/day | Score |",
         "|---|---|---|---|---|---|---|"]
    for f in FEATURES:
        L.append(f"| {names[f]} | {100 * sh['served_rate'][f]:+.2f} | {sh['profit_per_day'][f]:+,.0f} | "
                 f"{sh['van_km_per_day'][f]:+.1f} | {sh['violations'][f]:+.1f} | {sh['quiet_excess_per_day'][f]:+.1f} | "
                 f"{sh['score'][f]:+.2f} |")
    open(os.path.join(HERE, "results", "features.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
