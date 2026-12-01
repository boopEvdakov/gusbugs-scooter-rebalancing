# Shared benchmark v2: our results

All numbers are from the official `benchmark.py`. Means are over the cases of each group,
and a method's km and minutes are averaged only after checking that the solution is complete.


## Table 1. Full solutions with explicit edge_ids (main)

Every leg is given as `edge_ids` (greedy too: its evaluator-driven path is written out). Closures are known from the input file, as in the published set.

| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min | vs greedy, km | Runtime, s |
|---|---|---|---|---|---|---|---|---|
| easy | greedy | 331 | 331 | 0 | 18.39 | 25.0 | −0.0% | 0.00 |
| easy | ours_sa | 331 | 331 | 0 | 8.09 | 14.3 | −54.5% | 0.85 |
| medium | greedy | 330 | 330 | 0 | 71.80 | 61.8 | −0.0% | 0.01 |
| medium | ours_sa | 330 | 330 | 0 | 26.06 | 38.0 | −63.1% | 4.02 |
| hard | greedy | 330 | 330 | 0 | 216.46 | 112.1 | −0.0% | 0.12 |
| hard | ours_sa | 330 | 330 | 0 | 72.26 | 62.3 | −66.0% | 19.08 |
| edge | greedy | 9 | 9 | 0 | 2.96 | 5.3 | −0.0% | 0.00 |
| edge | ours_sa | 9 | 9 | 0 | 2.80 | 5.8 | −5.1% | 0.22 |

## Table 2. Stop plans only (evaluator router for everyone)

No `edge_ids` for anybody: this compares only the order and quantities of stops.

| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min | vs greedy, km | Runtime, s |
|---|---|---|---|---|---|---|---|---|
| easy | greedy | 331 | 331 | 0 | 18.39 | 25.0 | −0.0% | 0.00 |
| easy | ours_sa | 331 | 331 | 0 | 8.15 | 14.4 | −54.2% | 0.85 |
| medium | greedy | 330 | 330 | 0 | 71.80 | 61.8 | −0.0% | 0.01 |
| medium | ours_sa | 330 | 330 | 0 | 26.21 | 37.8 | −62.9% | 4.02 |
| hard | greedy | 330 | 330 | 0 | 216.46 | 112.1 | −0.0% | 0.12 |
| hard | ours_sa | 330 | 330 | 0 | 72.81 | 61.8 | −65.8% | 19.08 |
| edge | greedy | 9 | 9 | 0 | 2.96 | 5.3 | −0.0% | 0.00 |
| edge | ours_sa | 9 | 9 | 0 | 2.96 | 5.3 | −0.0% | 0.22 |

## Table 3. Closures not known in advance (dynamic mode)

The solver is not shown the closures. `ours_replan`: when a closure happens, the vans still on the road report where they are, and the rest of the work is planned again. `ours_no_replan`: the same blind plan with its own edge_ids is not changed after the closure, so the evaluator rejects it when it enters a closed road. `greedy_auto_reroute`: greedy without edge_ids, rerouted by the evaluator.

| Group | Method | Cases | Complete | Rejected | Distance, km | Makespan, min |
|---|---|---|---|---|---|---|
| easy | greedy_auto_reroute | 331 | 331 | 0 | 18.39 | 25.0 |
| easy | ours_no_replan | 331 | 143 | 188 | 7.19 | 12.7 |
| easy | ours_replan | 331 | 331 | 0 | 8.38 | 15.6 |
| medium | greedy_auto_reroute | 330 | 330 | 0 | 71.80 | 61.8 |
| medium | ours_no_replan | 330 | 141 | 189 | 25.39 | 35.5 |
| medium | ours_replan | 330 | 330 | 0 | 25.40 | 35.7 |
| hard | greedy_auto_reroute | 330 | 330 | 0 | 216.46 | 112.1 |
| hard | ours_no_replan | 330 | 75 | 255 | 70.97 | 62.2 |
| hard | ours_replan | 330 | 330 | 0 | 68.01 | 59.5 |
| edge | greedy_auto_reroute | 4 | 4 | 0 | 3.43 | 7.0 |
| edge | ours_no_replan | 4 | 1 | 3 | 2.00 | 4.0 |
| edge | ours_replan | 4 | 4 | 0 | 3.43 | 7.0 |
