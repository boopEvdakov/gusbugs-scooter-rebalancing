# Van fleet: depots, crew, capacity (`hard`, seed 301)

## Depot placement (p-median over van stops, Simulated Annealing vs brute force)

| Depots | SA solution (cells) | SA cost | Brute-force optimum | Optimum cost | Current corner cost |
|---|---|---|---|---|---|
| 1 | [(6, 5)] | 1744 | [(6, 5)] | 1744 | 3140 |
| 2 | [(6, 3), (7, 10)] | 1322 | [(6, 3), (7, 10)] | 1322 | 3140 |
| 3 | [(4, 4), (7, 10), (9, 2)] | 1018 | [(4, 4), (7, 10), (9, 2)] | 1018 | 3140 |

## Full simulation

| Configuration | Served % | Van km/day | Van cost/day, ₽ | Profit/day, ₽ | Violations |
|---|---|---|---|---|---|
| current corner depot | 67.3 | 66 | 5,780 | 25,317 | 0 |
| best 1 depot(s) | 68.8 | 61 | 5,937 | 25,817 | 0 |
| best 2 depot(s) | 69.1 | 47 | 5,256 | 26,644 | 0 |
| best 3 depot(s) | 68.7 | 42 | 4,801 | 26,832 | 0 |
| capacity 10, crew 1 | 67.3 | 66 | 5,780 | 25,317 | 0 |
| capacity 10, crew 2 | 69.3 | 75 | 8,162 | 23,915 | 0 |
| capacity 15, crew 1 | 69.8 | 83 | 7,386 | 24,862 | 0 |
| capacity 15, crew 2 | 70.8 | 78 | 8,655 | 24,017 | 0 |
| capacity 20, crew 1 | 70.4 | 84 | 7,439 | 25,144 | 0 |
| capacity 20, crew 2 | 70.2 | 77 | 8,721 | 23,722 | 0 |
