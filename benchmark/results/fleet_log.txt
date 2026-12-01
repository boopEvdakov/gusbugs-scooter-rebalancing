# Van fleet: depots, crew, capacity (`hard`, seed 301)

## Depot placement (p-median over van stops, Simulated Annealing vs brute force)

| Depots | SA solution (cells) | SA cost | Brute-force optimum | Optimum cost | Current corner cost |
|---|---|---|---|---|---|
| 1 | [(6, 4)] | 5349 | [(6, 4)] | 5349 | 9596 |
| 2 | [(4, 5), (9, 3)] | 4128 | [(4, 5), (9, 3)] | 4128 | 9596 |
| 3 | [(3, 4), (6, 10), (8, 3)] | 3112 | [(3, 4), (6, 10), (8, 3)] | 3112 | 9596 |

## Full simulation

| Configuration | Served % | Van km/day | Van cost/day, ₽ | Profit/day, ₽ | Violations |
|---|---|---|---|---|---|
| current corner depot | 71.7 | 188 | 21,161 | 254,410 | 0 |
| best 1 depot(s) | 72.0 | 150 | 19,820 | 256,039 | 0 |
| best 2 depot(s) | 72.1 | 125 | 18,746 | 257,654 | 0 |
| best 3 depot(s) | 71.5 | 101 | 17,638 | 255,903 | 0 |
| capacity 20, crew 1 | 70.1 | 199 | 21,467 | 247,614 | 1 |
| capacity 20, crew 2 | 72.4 | 240 | 32,251 | 245,711 | 0 |
| capacity 30, crew 1 | 71.7 | 188 | 21,161 | 254,410 | 0 |
| capacity 30, crew 2 | 72.7 | 222 | 31,969 | 247,121 | 0 |
| capacity 40, crew 1 | 72.0 | 177 | 20,558 | 256,054 | 1 |
| capacity 40, crew 2 | 73.6 | 204 | 30,994 | 251,671 | 0 |
