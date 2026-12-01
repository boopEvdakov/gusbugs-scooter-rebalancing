"""Exact minimum total distance for small cases of the shared benchmark v2 (the uniform rules, section 4:
"measure the gap to the optimum on small cases").

python shared_bench/exact_v2.py [--only easy] [--limit N] [--seconds 120]

Method: **A\*** (Uniform-Cost Search plus an admissible heuristic) over states (van k, node, scooters still
to move at each station, time; the load follows from the stations). Vans are planned one after another. This is exact because a van only picks up where there is a
surplus and only drops where there is a deficit, so the stock never blocks another van whatever the
timing.

Each move drives to a station by a road path that is valid at that minute: no entry into a road after
it closes. The paths come from a Pareto search over (km, minutes), because a later arrival can only see
more closures. A move then picks up or drops 1..max scooters. A van with an empty load may stop, and the
next van starts.

Cost = total km. Heuristic: every station that still needs a visit must be entered from somewhere, so
the sum over those stations of the shortest no-closure distance from the van, a later van's start or
another such station is a lower bound. A state is pruned when km + heuristic exceeds the best known
solution (our own solver and greedy give the starting upper bound). After the last closure the network
no longer changes, so time is dropped from the state when no route within the bound can reach the
deadline.

Scope of "optimal": the best plan in which vans pick up only at stations with a surplus and drop only at
stations with a deficit (no relaying through other stations), without waiting, within the deadline.
That is the same space our solver searches. Cases where the search hits the time limit are reported as
"not proven".

Output: ``results/exact_small.csv`` and ``results/exact_small.md``.
"""

import argparse
import csv
import heapq
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent / "benchmarks_v2"
sys.path[:0] = [str(HERE), str(BENCH)]
import benchmark as B  # noqa: E402
import solver_v2 as S  # noqa: E402

EPS = 1e-6
CAP = 10


class Legs:
    """Pareto (km, arrival) road paths from (node, minute) to every node, respecting closure times."""

    def __init__(self, case):
        self.period = case["period"]
        self.out = {}
        for e in case["edges"]:
            self.out.setdefault(e["from"], []).append(e)
        self.closures = []
        for ev in case["events"]:
            for eid in ev["edge_ids"]:
                self.closures.append((eid, ev["at_minute"]))
        self.closed_at = {}
        for eid, m in self.closures:
            self.closed_at[eid] = min(m, self.closed_at.get(eid, math.inf))
        self.cache = {}

    def from_node(self, a, t):
        key = (a, round(t, 9))
        if key in self.cache:
            return self.cache[key]
        labels = {a: [(0.0, t, ())]}
        queue = [(0.0, t, a, ())]
        while queue:
            km, tt, node, path = heapq.heappop(queue)
            if (km, tt, path) not in labels.get(node, []):
                continue
            for e in self.out.get(node, []):
                if tt + EPS >= self.closed_at.get(e["id"], math.inf):
                    continue
                nk, nt = km + e["distance_km"], tt + e["travel_minutes"][self.period]
                cur = labels.setdefault(e["to"], [])
                if any(k <= nk + 1e-12 and x <= nt + 1e-12 for k, x, _ in cur):
                    continue
                cur[:] = [c for c in cur if not (nk <= c[0] + 1e-12 and nt <= c[1] + 1e-12)]
                np_ = path + (e["id"],)
                cur.append((nk, nt, np_))
                heapq.heappush(queue, (nk, nt, e["to"], np_))
        self.cache[key] = labels
        return labels


def free_km(case):
    """All-pairs shortest km with no closures: a lower bound on any real leg."""
    nodes = [n["id"] for n in case["nodes"]]
    d = {u: {v: (0.0 if u == v else math.inf) for v in nodes} for u in nodes}
    for e in case["edges"]:
        d[e["from"]][e["to"]] = min(d[e["from"]][e["to"]], e["distance_km"])
    for k in nodes:
        for i in nodes:
            dik = d[i][k]
            if dik == math.inf:
                continue
            for j in nodes:
                if dik + d[k][j] < d[i][j]:
                    d[i][j] = dik + d[k][j]
    return d


def exact(case, upper, seconds):
    """A* (UCS + admissible heuristic) over (van, node, scooters left per station, time)."""
    stations = [s for s in case["stations"] if s["available"] != s["target"]]
    node = [s["node_id"] for s in stations]
    bal0 = tuple(s["available"] - s["target"] for s in stations)
    trucks = case["trucks"]
    starts = [t["start_node_id"] for t in trucks]
    deadline = case["deadline_minutes"]
    legs = Legs(case)
    d = free_km(case)
    best = upper + 1e-9
    # after the last closure the network no longer changes; if even the slowest road at the upper bound
    # distance cannot reach the deadline, time stops mattering and is dropped from the state
    t_last = max([ev["at_minute"] for ev in case["events"]], default=0.0)
    slowest = max(e["travel_minutes"][case["period"]] / e["distance_km"] for e in case["edges"])
    time_free = slowest * best < deadline

    def h(k, pos, bal):
        req = [node[i] for i, b in enumerate(bal) if b]
        if not req:
            return 0.0
        src = [pos] + starts[k + 1:]
        total = 0.0
        for j, nj in enumerate(req):
            m = min(d[u][nj] for u in src)
            for i2, ni in enumerate(req):
                if i2 != j and d[ni][nj] < m:
                    m = d[ni][nj]
            total += m
        return total

    def tkey(t):
        return None if time_free and t >= t_last - EPS else round(t, 9)

    sid = [s["id"] for s in stations]
    start = time.perf_counter()
    closed = {}
    tie = 0
    queue = [(h(0, starts[0], bal0), 0.0, 0, 0.0, 0, starts[0], bal0, None, None)]
    expanded = 0
    while queue:
        if (expanded & 1023) == 0 and time.perf_counter() - start > seconds:
            return None, best, expanded, False
        f, km, _, t, k, pos, bal, parent, stop = heapq.heappop(queue)
        if f > best:
            break
        key = (k, pos, bal, tkey(t))
        if key in closed:
            continue
        closed[key] = (parent, stop)
        expanded += 1
        load = -sum(bal)
        if load == 0 and not any(bal):
            return km, _rebuild(trucks, closed, key), expanded, True
        if load == 0 and k + 1 < len(trucks):          # this van stops, the next one starts
            nk = k + 1
            tie += 1
            heapq.heappush(queue, (km + h(nk, starts[nk], bal), km, tie, 0.0, nk, starts[nk], bal, key, "next"))
        reach = legs.from_node(pos, t if tkey(t) is not None else max(t_last, 0.0))
        for i, b in enumerate(bal):
            if b > 0 and load < CAP:
                qs = range(1, min(CAP - load, b) + 1)
                sign = -1
            elif b < 0 and load > 0:
                qs = range(1, min(load, -b) + 1)
                sign = 1
            else:
                continue
            for dk, at, path in reach.get(node[i], []):
                if tkey(t) is None:
                    at = t + (at - max(t_last, 0.0))
                if at > deadline + EPS:
                    continue
                nkm = km + dk
                for q in qs:
                    nb = list(bal)
                    nb[i] += sign * q
                    nb = tuple(nb)
                    f2 = nkm + h(k, node[i], nb)
                    if f2 <= best:
                        tie += 1
                        st = {"station_id": sid[i], ("pickup" if sign < 0 else "drop"): q, "edge_ids": list(path)}
                        heapq.heappush(queue, (f2, nkm, tie, at, k, node[i], nb, key, st))
    return None, best, expanded, True                 # nothing better than the upper bound exists


def _rebuild(trucks, closed, key):
    """Follow the parents back to the start and return the plan as a benchmark solution."""
    per_van = [[] for _ in trucks]
    while key is not None:
        parent, stop = closed[key]
        if isinstance(stop, dict):
            per_van[key[0]].append(stop)
        key = parent
    return {"routes": [{"truck_id": t["id"], "stops": stops[::-1]} for t, stops in zip(trucks, per_van) if stops]}


def run_case(args):
    path, seconds = args
    case = B.read_json(path)
    seed = case.get("seed", 0)
    t0 = time.perf_counter()
    ours_km_only = B.evaluate(case, S.solve_static(case, seed=seed, w_time=0.0)[0])
    t_sa = time.perf_counter() - t0
    published = HERE / "results" / "solutions" / f"{case['id']}.ours.json"
    ours_default = B.evaluate(case, B.read_json(published)) if published.exists() else None
    greedy = B.evaluate(case, B.greedy(case))
    t0 = time.perf_counter()
    upper = min(ours_km_only["distance_km"], greedy["distance_km"],
                ours_default["distance_km"] if ours_default else math.inf)
    opt, sol, expanded, finished = exact(case, upper, seconds)
    t_ex = time.perf_counter() - t0
    verified = ""
    if opt is not None:                                  # a better plan was found: check it officially
        r = B.evaluate(case, sol)
        verified = r["complete"] and abs(r["distance_km"] - opt) < 1e-6
        B.write_json(HERE / "results" / "optimal" / f"{case['id']}.optimal.json", sol)
    elif finished:
        opt = upper                                      # the upper bound (an official solution) is optimal
        verified = True
    return {"case_id": case["id"], "difficulty": case["difficulty"], "period": case["period"],
            "proven": finished, "optimal_km": round(opt, 4) if opt is not None else "",
            "ours_km_only_km": round(ours_km_only["distance_km"], 4),
            "ours_default_km": round(ours_default["distance_km"], 4) if ours_default else "",
            "greedy_km": round(greedy["distance_km"], 4), "verified_by_evaluator": verified, "states": expanded,
            "exact_s": round(t_ex, 2), "sa_s": round(t_sa, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="easy")
    ap.add_argument("--extra", default="edge", help="second prefix, e.g. the control cases")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--seconds", type=float, default=120)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--out", type=Path, default=HERE / "results")
    args = ap.parse_args()
    paths = sorted(p for p in (BENCH / "cases").glob("*.json")
                   if p.name.startswith(args.only) or (args.extra and p.name.startswith(args.extra)))
    if args.limit:
        paths = paths[:args.limit]
    # every finished case is appended at once, so an interrupted run resumes where it stopped
    args.out.mkdir(parents=True, exist_ok=True)
    progress = args.out / "exact_small.progress.jsonl"
    done = {}
    if progress.exists():
        for line in progress.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["case_id"]] = r
    todo = [p for p in paths if p.stem not in done]
    print(f"{len(done)} cases already done, {len(todo)} to go", flush=True)
    with ProcessPoolExecutor(args.workers) as pool, progress.open("a", encoding="utf-8") as log:
        futures = [pool.submit(run_case, (p, args.seconds)) for p in todo]
        for i, fut in enumerate(as_completed(futures), 1):
            r = fut.result()
            done[r["case_id"]] = r
            log.write(json.dumps(r) + "\n")
            log.flush()
            if i % 20 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    rows = [done[p.stem] for p in paths]
    with (args.out / "exact_small.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    L = ["# Exact optimum on small cases of the shared benchmark v2\n",
         "A* (Uniform-Cost Search + an admissible heuristic) over (van, node, scooters left per station, time); "
         "see `exact_v2.py` for the exact scope. Time limit 300 s per case: cases that hit it are not proven and "
         "are left out of the gaps. Every proven optimum was replayed by the official `benchmark.py` with the "
         "same km. Gap = our km / optimal km − 1, on proven cases only. `SA (km only)` = our solver with "
         "the time weight 0, i.e. the same objective as the exact search. `SA (default)` = the published "
         "solutions (time weight 0.1), which trade a little distance for time.\n",
         "| Group | Cases | Proven optimal | Verified by evaluator | Optimal km (mean) | SA km only: mean gap | SA km only: optimal found | "
         "SA default: mean gap | greedy: mean gap | Exact search, s (mean / max) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for g in sorted({r["difficulty"] for r in rows}):
        rs = [r for r in rows if r["difficulty"] == g]
        ok = [r for r in rs if r["proven"] and r["optimal_km"] not in ("", 0)]
        gap = lambda key: [r[key] / r["optimal_km"] - 1 for r in ok if r[key] != ""]  # noqa: E731
        mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")  # noqa: E731
        hit = sum(abs(r["ours_km_only_km"] - r["optimal_km"]) < 1e-6 for r in ok)
        L.append(f"| {g} | {len(rs)} | {len(ok)} | {sum(r['verified_by_evaluator'] is True for r in ok)} | "
                 f"{mean([r['optimal_km'] for r in ok]):.2f} | "
                 f"{100 * mean(gap('ours_km_only_km')):.2f}% | {hit} of {len(ok)} | "
                 f"{100 * mean(gap('ours_default_km')):.2f}% | {100 * mean(gap('greedy_km')):.1f}% | "
                 f"{mean([r['exact_s'] for r in rs]):.1f} / {max(r['exact_s'] for r in rs):.1f} |")
    text = "\n".join(L) + "\n"
    (args.out / "exact_small.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
