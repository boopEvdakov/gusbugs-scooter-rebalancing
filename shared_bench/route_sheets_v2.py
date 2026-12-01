"""Expected results of the brief (slide 24) for the shared benchmark v2.

python shared_bench/route_sheets_v2.py [case_id ...]

For each case the script writes:
1. the allocation plan: which van serves which stations, and how many scooters it picks up or drops;
2. the route sheet of every van: stations in order, the road path between them, and the depart / arrive
   minute of every edge;
3. final metric 1: the time to complete all tasks (the slowest van);
4. final metric 2: the total distance of all vans.

It also shows what happens when the closures are not known in advance: the solution with re-planning
and the blind plan without it.

The routes come from our saved solutions (``results/solutions``, written by run_v2.py), replayed by the
official benchmark.py. Output: ``results/route_sheets_v2.md``.
Without arguments, the script takes one case per difficulty and the demo case.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent / "benchmarks_v2"
sys.path[:0] = [str(HERE), str(BENCH)]
import benchmark as B  # noqa: E402
import solver_v2 as S  # noqa: E402

DEFAULT = ["easy_morning_s11", "medium_daytime_s110", "hard_evening_s11"]


def sheet(case, result, title):
    edges = {e["id"]: e for e in case["edges"]}
    L = [f"\n### {title}\n",
         f"**Final metric 1** (time to complete all tasks): **{result['makespan_minutes']:.1f} min**. "
         f"**Final metric 2** (total distance): **{result['distance_km']:.2f} km**. "
         f"Complete: {'yes' if result['complete'] else 'no'}, unmet target: {result['unmet_target']}.\n",
         "Allocation plan:\n", "| Van | Stations (+ pick up / − drop) | km | finishes at, min |", "|---|---|---|---|"]
    for r in result["routes"]:
        plan = ", ".join(f"{v['station_id']} {'+' + str(v['pickup']) if v['pickup'] else ''}"
                         f"{'−' + str(v['drop']) if v['drop'] else ''}" for v in r["visits"]) or "not used"
        L.append(f"| {r['truck_id']} | {plan} | {r['distance_km']:.2f} | {r['minutes']:.1f} |")
    for r in result["routes"]:
        if not r["visits"]:
            continue
        L += [f"\nRoute sheet **{r['truck_id']}**:\n",
              "| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |",
              "|---|---|---|---|---|---|---|---|"]
        start, leave = 0, 0.0
        for j, v in enumerate(r["visits"], 1):
            tr = r["traversals"][start:v["edges_traversed"]]
            path = " → ".join([edges[tr[0]["edge_id"]]["from"]] + [edges[t["edge_id"]]["to"] for t in tr]) if tr else "same node"
            dep = tr[0]["depart_minute"] if tr else leave
            km = sum(edges[t["edge_id"]]["distance_km"] for t in tr)
            act = f"+{v['pickup']}" if v["pickup"] else f"−{v['drop']}" if v["drop"] else "pass"
            L.append(f"| {j} | {v['station_id']} {act} | {path} | {dep:.1f} | {v['at_minute']:.1f} | "
                     f"{v['at_minute'] - dep:.1f} | {km:.2f} | {v['load_after']} |")
            start, leave = v["edges_traversed"], v["at_minute"]
    return L


def main(ids):
    L = ["# Shared benchmark v2: allocation plans, route sheets, final metrics\n",
         "Our solver: Uniform-Cost Search for road paths, nearest-neighbour start, simulated annealing over the "
         "stop sequences of all vans. Every route is replayed by the official `benchmark.py` with explicit `edge_ids`. "
         "Times use the edge weights of the case's period (traffic). The routes of all 1000 cases are in `results/solutions/`.\n"]
    for cid in ids:
        case = B.read_json(BENCH / "cases" / f"{cid}.json")
        g = B.evaluate(case, B.greedy(case))
        sol_path = HERE / "results" / "solutions" / f"{cid}.ours.json"
        ours = B.read_json(sol_path) if sol_path.exists() else S.solve_static(case, seed=case.get("seed", 0))[0]
        r = B.evaluate(case, ours)
        moves = sum(max(0, s["available"] - s["target"]) for s in case["stations"])
        L += [f"\n## {cid}\n",
              f"{case['difficulty']}, period {case['period']}, deadline {case['deadline_minutes']} min. {len(case['nodes'])} nodes, "
              f"{len(case['stations'])} stations, {len(case['trucks'])} vans of 10 (empty at the start), {moves} scooters to move. "
              f"Closures: " + (", ".join(f"minute {e['at_minute']}: {', '.join(e['edge_ids'])}" for e in case["events"]) or "none") + ".\n",
              "| Method | Complete | Metric 1: time, min | Metric 2: distance, km |", "|---|---|---|---|",
              f"| greedy (baseline of the set) | {g['complete']} | {g['makespan_minutes']:.1f} | {g['distance_km']:.2f} |",
              f"| ours, closures known from the input | {r['complete']} | {r['makespan_minutes']:.1f} | {r['distance_km']:.2f} |"]
        dyn = None
        if case["events"]:
            dyn_sol, info = S.solve_dynamic(case, seed=case.get("seed", 0))
            dyn = B.evaluate(case, dyn_sol)
            blind, _ = S.solve_static({**case, "events": []}, seed=case.get("seed", 0))
            try:
                br = B.evaluate(case, blind)
                blind_txt = f"| ours, closures announced live, **no** re-planning | {br['complete']} | {br['makespan_minutes']:.1f} | {br['distance_km']:.2f} |"
            except ValueError as e:
                blind_txt = f"| ours, closures announced live, **no** re-planning | rejected by the evaluator: {e} | — | — |"
            rr = B.evaluate(case, S.solve_dynamic(case, seed=case.get("seed", 0), replan=False)[0])
            L += [f"| ours, closures announced live, re-planning ({len(info['replans'])} re-plans) | {dyn['complete']} | "
                  f"{dyn['makespan_minutes']:.1f} | {dyn['distance_km']:.2f} |",
                  f"| ours, closures announced live, re-route only (same order of stops) | {rr['complete']} | "
                  f"{rr['makespan_minutes']:.1f} | {rr['distance_km']:.2f} |", blind_txt]
        L += sheet(case, r, "Our solution (closures known from the input)")
        if dyn is not None:
            L += sheet(case, dyn, "Our solution when the closures are announced only when they happen (re-planning)")
    out = HERE / "results" / "route_sheets_v2.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("->", out)


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT)
