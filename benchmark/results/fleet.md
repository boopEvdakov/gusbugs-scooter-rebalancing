# Van fleet: depots, crew, capacity (`hard`, seed 301)

## Depot placement (p-median over van stops, Simulated Annealing vs brute force)

| Depots | SA solution (cells) | SA cost | Brute-force optimum | Optimum cost | Current corner cost |
|---|---|---|---|---|---|
| 1 | [(6, 5)] | 1741 | [(6, 5)] | 1741 | 3165 |
| 2 | [(6, 4), (6, 10)] | 1343 | [(6, 4), (6, 10)] | 1343 | 3165 |
| 3 | [(4, 4), (6, 10), (9, 2)] | 1052 | [(4, 4), (6, 10), (9, 2)] | 1052 | 3165 |

## Full simulation

| Configuration | Served % | Van km/day | Van cost/day, ₽ | Profit/day, ₽ | Violations |
|---|---|---|---|---|---|
| current corner depot | 67.8 | 68 | 5,799 | 25,551 | 0 |
| best 1 depot(s) | 69.5 | 59 | 5,684 | 26,432 | 0 |
| best 2 depot(s) | 68.4 | 43 | 4,720 | 26,779 | 0 |
| best 3 depot(s) | 69.0 | 41 | 4,634 | 27,173 | 0 |
| capacity 10, crew 1 | 67.8 | 68 | 5,799 | 25,551 | 0 |
| capacity 10, crew 2 | 69.4 | 75 | 8,053 | 23,994 | 0 |
| capacity 15, crew 1 | 70.4 | 77 | 6,667 | 25,893 | 0 |
| capacity 15, crew 2 | 71.1 | 72 | 8,139 | 24,717 | 0 |
| capacity 20, crew 1 | 70.9 | 80 | 7,049 | 25,664 | 0 |
| capacity 20, crew 2 | 71.1 | 76 | 8,587 | 24,276 | 0 |
