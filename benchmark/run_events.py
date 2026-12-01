"""City events: does the agent adapt, and does it come back afterwards?

Compares the agent that uses the city's announcements (road closures, construction sites,
a concert) with the same agent that ignores them. Reports the served share on normal days,
during events and in the 3 days after each temporary event ends (recovery).

    python run_events.py                 # medium and hard, 3 demand seeds each
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench                                                    # noqa: E402
import make_scenarios                                           # noqa: E402

POLICIES = ["scooter_ai_policy:SmartAgentNoEvents", "scooter_ai_policy:SmartAgent"]
SCEN = [("medium", s) for s in (201, 202, 203)] + [("hard", s) for s in (301, 302, 303)]


def windows(sc):
    ev = [e for e in sc["events"] if e.get("temporary")]
    during = sorted({d for e in ev for d in range(e["start_day"], e["end_day"] + 1)})
    after = sorted({d for e in ev for d in range(e["end_day"] + 1, e["end_day"] + 4) if d < sc["days"]} - set(during))
    normal = [d for d in range(1, sc["days"]) if d not in during and d not in after]
    return dict(normal=normal, during=during, after=after)


def job(args):
    level, seed, spec = args
    sc = make_scenarios.build(level, seed)
    pol = bench.load_policy(spec)
    s, per_day, _ = bench.evaluate(sc, pol, verbose=False)
    w = windows(sc)
    out = dict(level=level, seed=seed, policy=spec.split(":")[-1], served_rate=s["served_rate"],
               violations=s["violations"], van_km=s["van_km_per_day"], profit=s["profit_per_day"])
    for k, days in w.items():
        req = sum(per_day[d]["requests"] for d in days)
        out[k] = sum(per_day[d]["served"] for d in days) / max(1, req)
    out["violations_during"] = sum(per_day[d]["violations"] for d in w["during"])
    return out


def main():
    jobs = [(l, s, p) for l, s in SCEN for p in POLICIES]
    with ProcessPoolExecutor(min(len(jobs), os.cpu_count() or 2)) as ex:
        rows = list(ex.map(job, jobs))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(rows, open(os.path.join(HERE, "results", "events.json"), "w"), indent=1, default=float)
    L = ["# City events: adaptation and recovery\n",
         "Served share of ride requests, mean ± std over 3 demand seeds. 'during' = days with a road closure, "
         "construction or concert; 'after' = the 3 days after a temporary event ends.\n",
         "| Scenario | Agent | Normal days | During events | After events (recovery) | Violations | Profit / day, ₽ |",
         "|---|---|---|---|---|---|---|"]
    for level in ("medium", "hard"):
        for p in [x.split(":")[-1] for x in POLICIES]:
            R = [r for r in rows if r["level"] == level and r["policy"] == p]
            f = lambda k: f"{100 * np.mean([r[k] for r in R]):.1f} ± {100 * np.std([r[k] for r in R]):.1f}"
            name = "ignores announcements" if p.endswith("NoEvents") else "uses announcements"
            L.append(f"| {level} | {name} | {f('normal')} | {f('during')} | {f('after')} | "
                     f"{np.mean([r['violations'] for r in R]):.1f} | {np.mean([r['profit'] for r in R]):,.0f} |")
    open(os.path.join(HERE, "results", "events.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
