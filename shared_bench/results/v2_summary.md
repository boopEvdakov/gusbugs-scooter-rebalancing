# Shared benchmark v2: our results

All numbers are from the official `benchmark.py`. Means are over the cases of each group,
and a method's km and minutes are averaged only after checking that the solution is complete.


## Table 1. Full solutions with explicit edge_ids (main)

Every leg is given as `edge_ids` (greedy too: its evaluator-driven path is written out). Closures are known from the input file, as in the published set.

| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min | vs greedy, km | Runtime, s |
|---|---|---|---|---|---|---|---|---|
| easy | greedy | 331 | 331 | 0 | 18.39 | 25.0 | −0.0% | 0.00 |
| easy | ours_sa | 331 | 331 | 0 | 8.12 | 13.1 | −54.4% | 0.87 |
| medium | greedy | 330 | 330 | 0 | 71.80 | 61.8 | −0.0% | 0.01 |
| medium | ours_sa | 330 | 330 | 0 | 25.95 | 29.0 | −63.2% | 3.18 |
| hard | greedy | 330 | 330 | 0 | 216.46 | 112.1 | −0.0% | 0.12 |
| hard | ours_sa | 330 | 330 | 0 | 71.88 | 52.2 | −66.3% | 16.96 |
| edge | greedy | 9 | 9 | 0 | 2.96 | 5.3 | −0.0% | 0.00 |
| edge | ours_sa | 9 | 9 | 0 | 2.80 | 5.8 | −5.1% | 0.24 |

## Table 2. Stop plans only (evaluator router for everyone)

No `edge_ids` for anybody: this compares only the order and quantities of stops.

| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min | vs greedy, km | Runtime, s |
|---|---|---|---|---|---|---|---|---|
| easy | greedy | 331 | 331 | 0 | 18.39 | 25.0 | −0.0% | 0.00 |
| easy | ours_sa | 331 | 331 | 0 | 8.18 | 13.1 | −54.0% | 0.87 |
| medium | greedy | 330 | 330 | 0 | 71.80 | 61.8 | −0.0% | 0.01 |
| medium | ours_sa | 330 | 330 | 0 | 26.11 | 28.9 | −62.9% | 3.18 |
| hard | greedy | 330 | 330 | 0 | 216.46 | 112.1 | −0.0% | 0.12 |
| hard | ours_sa | 330 | 330 | 0 | 72.44 | 51.8 | −66.0% | 16.96 |
| edge | greedy | 9 | 9 | 0 | 2.96 | 5.3 | −0.0% | 0.00 |
| edge | ours_sa | 9 | 9 | 0 | 2.96 | 5.3 | −0.0% | 0.24 |

## Table 3. Closures not known in advance (dynamic mode)

The solver is not shown the closures. `ours_replan`: when a closure happens, the vans still on the road report where they are, and the rest of the work is planned again. `ours_no_replan`: the same blind plan with its own edge_ids is not changed after the closure, so the evaluator rejects it when it enters a closed road. `ours_reroute_only`: the same blind plan keeps its order of stops; after the closure only the road paths (and the quantities that still fit) are recomputed. `greedy_auto_reroute`: greedy without edge_ids, rerouted by the evaluator. Our three rows start from the same blind plan (same seed).

| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min |
|---|---|---|---|---|---|---|
| easy | greedy_auto_reroute | 331 | 331 | 0 | 18.39 | 25.0 |
| easy | ours_no_replan | 331 | 143 | 188 | 7.24 | 11.3 |
| easy | ours_reroute_only | 331 | 331 | 0 | 8.76 | 14.7 |
| easy | ours_replan | 331 | 331 | 0 | 8.43 | 13.9 |
| medium | greedy_auto_reroute | 330 | 330 | 0 | 71.80 | 61.8 |
| medium | ours_no_replan | 330 | 139 | 191 | 25.37 | 27.7 |
| medium | ours_reroute_only | 330 | 330 | 0 | 26.44 | 30.3 |
| medium | ours_replan | 330 | 330 | 0 | 25.42 | 28.7 |
| hard | greedy_auto_reroute | 330 | 330 | 0 | 216.46 | 112.1 |
| hard | ours_no_replan | 330 | 82 | 248 | 70.01 | 50.5 |
| hard | ours_reroute_only | 330 | 330 | 0 | 72.59 | 53.0 |
| hard | ours_replan | 330 | 330 | 0 | 67.74 | 49.9 |
| edge | greedy_auto_reroute | 4 | 4 | 0 | 3.43 | 7.0 |
| edge | ours_no_replan | 4 | 1 | 3 | 2.00 | 4.0 |
| edge | ours_reroute_only | 4 | 4 | 0 | 3.43 | 7.0 |
| edge | ours_replan | 4 | 4 | 0 | 3.43 | 7.0 |
