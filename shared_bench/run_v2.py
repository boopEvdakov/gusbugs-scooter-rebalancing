"""Run our solver on the shared benchmark v2 under the uniform rules (shared/uniform_rules_for_everyone.txt).

python shared_bench/run_v2.py [--bench benchmarks_v2] [--only hard] [--limit 50]

Each case is first checked against the SHA-256 in manifest.json, then every method is checked by
the official benchmark.py.

Three tables, never mixed:

1. Full solutions with explicit ``edge_ids`` on every leg (main table). The greedy baseline gets
   ``edge_ids`` too: its route, as driven by the evaluator, is written out edge by edge.
2. Stop plans only: no ``edge_ids`` for anybody, and the evaluator's router drives everyone.
3. Closures during the trip. The solver is not shown the closures. When a closure happens, the vans
   still on the road report where they are and the rest of the work is planned again. This row is
   compared with the same blind plan that is not changed afterwards.

Results:
- ``shared_bench/results/v2_results.csv``: every case and method;
- ``shared_bench/results/v2_summary.md``: the summary;
- ``shared_bench/results/solutions/``: our solutions.
"""

import argparse
import csv
import hashlib
import inspect
import json
import os
import shutil
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import solver_v2 as S  # noqa: E402

B = None


def load_evaluator(bench):
    global B
    if B is None:
        sys.path.insert(0, str(bench))
        import benchmark
        B = benchmark
    return B


def with_edges(result, solution):
    """Write out the path the evaluator drove for a solution without edge_ids."""
    routes = []
    by_truck = {r["truck_id"]: r for r in result["routes"]}
    for route in solution["routes"]:
        driven = by_truck[route["truck_id"]]
        stops, start = [], 0
        for stop, visit in zip(route["stops"], driven["visits"]):
            end = visit["edges_traversed"]
            stops.append({**{k: v for k, v in stop.items() if k != "edge_ids"},
                          "edge_ids": driven["edge_ids"][start:end]})
            start = end
        routes.append({"truck_id": route["truck_id"], "stops": stops})
    return {"routes": routes}


def strip(solution):
    return {"routes": [{"truck_id": r["truck_id"],
                        "stops": [{k: v for k, v in s.items() if k != "edge_ids"} for s in r["stops"]]}
                       for r in solution["routes"]]}


def check(case, solution):
    try:
        r = B.evaluate(case, solution)
        return {"status": "ok", "complete": r["complete"], "unmet_target": r["unmet_target"],
                "distance_km": round(r["distance_km"], 4), "makespan_minutes": round(r["makespan_minutes"], 4),
                "vehicle_minutes": round(r["vehicle_minutes"], 4), "reroute_count": r["reroute_count"]}
    except (ValueError, KeyError, TypeError) as error:
        return {"status": "rejected", "complete": False, "error": str(error)}


def run_case(args):
    path, bench, outdir = args
    load_evaluator(bench)
    case = B.read_json(path)
    seed = case.get("seed", 0)
    rows = []

    def add(table, method, sol, seconds, extra=None):
        rows.append({"case_id": case["id"], "difficulty": case["difficulty"], "period": case["period"],
                     "events": len(case["events"]), "table": table, "method": method,
                     "runtime_s": round(seconds, 2), **check(case, sol), **(extra or {})})

    t = time.perf_counter()
    greedy = B.greedy(case)
    g_auto = B.evaluate(case, greedy)
    tg = time.perf_counter() - t
    add("1_edge_ids", "greedy", with_edges(g_auto, greedy), tg)
    add("2_stop_plan", "greedy", greedy, tg)

    t = time.perf_counter()
    ours, _ = S.solve_static(case, seed=seed)
    ts = time.perf_counter() - t
    add("1_edge_ids", "ours_sa", ours, ts)
    add("2_stop_plan", "ours_sa", strip(ours), ts)

    if case["events"]:
        t = time.perf_counter()
        dyn, info = S.solve_dynamic(case, seed=seed)
        add("3_closures_unknown", "ours_replan", dyn, time.perf_counter() - t,
            {"replans": len(info["replans"])})
        t = time.perf_counter()
        reroute, _ = S.solve_dynamic(case, seed=seed, replan=False)
        add("3_closures_unknown", "ours_reroute_only", reroute, time.perf_counter() - t)
        blind_case = {**case, "events": []}
        t = time.perf_counter()
        blind, _ = S.solve_static(blind_case, seed=seed)
        add("3_closures_unknown", "ours_no_replan", blind, time.perf_counter() - t)
        add("3_closures_unknown", "greedy_auto_reroute", greedy, tg)
    else:
        dyn = None
    if outdir:
        B.write_json(Path(outdir) / f"{case['id']}.ours.json", ours)
        if dyn is not None:
            B.write_json(Path(outdir) / f"{case['id']}.ours_replan.json", dyn)
    return rows


def verify_manifest(bench, paths):
    manifest = json.loads((bench / "manifest.json").read_text(encoding="utf-8"))
    known = {}

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v):
                    known[k] = v
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
            if all(isinstance(v, dict) for v in x):
                for v in x:
                    name = v.get("path") or v.get("file") or v.get("id")
                    digest = v.get("sha256")
                    if name and digest:
                        known[Path(str(name)).stem] = digest
    walk(manifest)
    bad = [p.name for p in paths if p.stem in known
           and hashlib.sha256(p.read_bytes()).hexdigest() != known[p.stem]]
    checked = sum(p.stem in known for p in paths)
    return checked, bad


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def summarize(rows):
    L = ["# Shared benchmark v2: our results\n",
         "All numbers are from the official `benchmark.py`. Means are over the cases of each group,",
         "and a method's km and minutes are averaged only after checking that the solution is complete.\n"]
    groups = ["easy", "medium", "hard", "edge"]

    def table(name, methods, title, note):
        L.extend([f"\n## {title}\n", note + "\n",
                  "| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min | vs greedy, km | Runtime, s |",
                  "|---|---|---|---|---|---|---|---|---|"])
        for g in groups:
            sub = [r for r in rows if r["table"] == name and r["difficulty"] == g]
            if not sub:
                continue
            base = {r["case_id"]: r for r in sub if r["method"] == "greedy"}
            for m in methods:
                rs = [r for r in sub if r["method"] == m]
                if not rs:
                    continue
                ok = [r for r in rs if r["complete"]]
                gain = [1 - r["distance_km"] / base[r["case_id"]]["distance_km"] for r in ok
                        if r["case_id"] in base and base[r["case_id"]]["complete"]
                        and base[r["case_id"]]["distance_km"] > 0]
                L.append(f"| {g} | {m} | {len(rs)} | {len(ok)} | {sum(r['status'] == 'rejected' for r in rs)} | "
                         f"{mean([r['distance_km'] for r in ok]):.2f} | {mean([r['makespan_minutes'] for r in ok]):.1f} | "
                         f"{'−' + format(100 * mean(gain), '.1f') + '%' if gain else '—'} | "
                         f"{mean([r['runtime_s'] for r in rs]):.2f} |")

    table("1_edge_ids", ["greedy", "ours_sa"], "Table 1. Full solutions with explicit edge_ids (main)",
          "Every leg is given as `edge_ids` (greedy too: its evaluator-driven path is written out). "
          "Closures are known from the input file, as in the published set.")
    table("2_stop_plan", ["greedy", "ours_sa"], "Table 2. Stop plans only (evaluator router for everyone)",
          "No `edge_ids` for anybody: this compares only the order and quantities of stops.")
    L.append("\n## Table 3. Closures not known in advance (dynamic mode)\n")
    L.append("The solver is not shown the closures. `ours_replan`: when a closure happens, the vans still "
             "on the road report where they are, and the rest of the work is planned again. `ours_no_replan`: "
             "the same blind plan with its own edge_ids is not changed after the closure, so the evaluator rejects it "
             "when it enters a closed road. `ours_reroute_only`: the same blind plan keeps its order of stops; "
             "after the closure only the road paths (and the quantities that still fit) are recomputed. "
             "`greedy_auto_reroute`: greedy without edge_ids, rerouted by the evaluator. Our three rows start "
             "from the same blind plan (same seed).\n")
    L.extend(["| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min |",
              "|---|---|---|---|---|---|---|"])
    for g in groups:
        for m in ["greedy_auto_reroute", "ours_no_replan", "ours_reroute_only", "ours_replan"]:
            rs = [r for r in rows if r["table"] == "3_closures_unknown" and r["difficulty"] == g and r["method"] == m]
            if not rs:
                continue
            ok = [r for r in rs if r["complete"]]
            L.append(f"| {g} | {m} | {len(rs)} | {len(ok)} | {sum(r['status'] == 'rejected' for r in rs)} | "
                     f"{mean([r['distance_km'] for r in ok]):.2f} | {mean([r['makespan_minutes'] for r in ok]):.1f} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", type=Path, default=HERE.parent / "benchmarks_v2")
    ap.add_argument("--only")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--out", type=Path, default=HERE / "results")
    args = ap.parse_args()
    bench = args.bench.resolve()
    paths = sorted((bench / "cases").glob("*.json"))
    if args.only:
        paths = [p for p in paths if p.name.startswith(args.only)]
    if args.limit:
        paths = paths[:args.limit]
    checked, bad = verify_manifest(bench, paths)
    print(f"manifest: {checked}/{len(paths)} cases checked, {len(bad)} mismatches {bad[:5]}")
    if bad or checked != len(paths):
        sys.exit("stopped: some cases are not in manifest.json or differ from it")
    tmp = args.out.with_name(args.out.name + ".running")
    shutil.rmtree(tmp, ignore_errors=True)
    sol_dir = tmp / "solutions"
    sol_dir.mkdir(parents=True)
    rows = []
    with ProcessPoolExecutor(args.workers) as pool:
        for i, rs in enumerate(pool.map(run_case, [(p, bench, sol_dir) for p in paths], chunksize=1)):
            rows.extend(rs)
            if (i + 1) % 50 == 0:
                print(f"{i + 1}/{len(paths)}", flush=True)
    fields = ["case_id", "difficulty", "period", "events", "table", "method", "status", "complete",
              "unmet_target", "distance_km", "makespan_minutes", "vehicle_minutes", "reroute_count",
              "replans", "runtime_s", "error"]
    with (tmp / "v2_results.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    text = summarize(rows)
    (tmp / "v2_summary.md").write_text(text, encoding="utf-8", newline="\n")
    params = {"cases": len(paths), "subset": {"only": args.only, "limit": args.limit},
              "w_time": inspect.signature(S.solve_static).parameters["w_time"].default,
              "seed": "the case's own seed", "iters": "3000 + 400 x stations with an imbalance, 2 restarts",
              "evaluator_sha256": hashlib.sha256((bench / "benchmark.py").read_bytes()).hexdigest(),
              "solver_sha256": hashlib.sha256((HERE / "solver_v2.py").read_bytes()).hexdigest(),
              "finished": time.strftime("%Y-%m-%d %H:%M:%S")}
    (tmp / "run_params.json").write_text(json.dumps(params, indent=2), encoding="utf-8")
    # publish only a finished run, so the table and the saved routes always come from the same run
    old = args.out.with_name(args.out.name + ".previous")
    shutil.rmtree(old, ignore_errors=True)
    if args.out.exists():
        args.out.rename(old)
    tmp.rename(args.out)
    shutil.rmtree(old, ignore_errors=True)
    print(text)


if __name__ == "__main__":
    main()
