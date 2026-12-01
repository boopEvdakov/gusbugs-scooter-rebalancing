# Exact optimum on small cases of the shared benchmark v2

A* (Uniform-Cost Search + an admissible heuristic) over (van, node, scooters left per station, time); see `exact_v2.py` for the exact scope. Time limit 300 s per case: cases that hit it are not proven and are left out of the gaps. Every proven optimum was replayed by the official `benchmark.py` with the same km. Gap = our km / optimal km − 1, on proven cases only. `SA (km only)` = our solver with the time weight 0, i.e. the same objective as the exact search. `SA (default)` = the published solutions (time weight 0.1), which trade a little distance for time.

| Group | Cases | Proven optimal | Verified by evaluator | Optimal km (mean) | SA km only: mean gap | SA km only: optimal found | SA default: mean gap | greedy: mean gap | Exact search, s (mean / max) |
|---|---|---|---|---|---|---|---|---|---|
| easy | 331 | 297 | 297 | 7.58 | 2.24% | 215 of 297 | 2.07% | 137.5% | 64.7 / 704.7 |
| edge | 9 | 8 | 8 | 3.15 | 0.00% | 8 of 8 | 0.00% | 8.8% | 0.0 / 0.1 |
