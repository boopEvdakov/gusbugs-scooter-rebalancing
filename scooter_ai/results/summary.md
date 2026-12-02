# Results

Scenario `hard` of the shared benchmark (4 weeks, 7 Dec 2026 - 3 Jan 2027: holidays, 3 new hotspots, 2 bridge closures, a construction site, a concert). Every strategy runs on the same benchmark evaluator, mean ± std over demand seeds [301, 302, 303], evaluation days 8-28.

| Policy | Served % | Served / day | Lost / day | Van km / day | Ride min / scooter / day | Profit / day, ₽ | New hotspots, % | During events, % | Holidays, % | Holidays van km | Quiet-zone excess | Bonuses ₽/day | Violations |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no rebalancing | 55.9 ± 1.1 | 188 | 148 | 49 | 13.7 | 21655 ± 412 | 50.6 ± 2.5 | 55.6 ± 1.8 | 57.3 ± 2.3 | 49 | 26 | 0 | 0.0 |
| naive history (censored) | 52.2 ± 0.4 | 175 | 161 | 40 | 12.7 | 20163 ± 195 | 47.1 ± 0.7 | 52.4 ± 1.5 | 52.4 ± 3.1 | 40 | 28 | 0 | 0.0 |
| static map layout | 56.4 ± 0.5 | 190 | 146 | 47 | 13.8 | 22024 ± 128 | 50.8 ± 4.7 | 56.4 ± 1.9 | 57.4 ± 2.7 | 47 | 12 | 0 | 0.0 |
| smart, greedy van routes | 62.6 ± 1.2 | 210 | 126 | 70 | 15.4 | 22758 ± 438 | 54.9 ± 4.2 | 62.9 ± 1.5 | 62.5 ± 2.1 | 68 | 18 | 17 | 0.0 |
| smart, no exploration | 61.5 ± 1.2 | 207 | 129 | 59 | 15.1 | 23146 ± 297 | 54.1 ± 4.9 | 61.2 ± 1.6 | 63.3 ± 1.0 | 63 | 21 | 20 | 0.0 |
| smart, constant eps=5% | 64.3 ± 1.3 | 216 | 120 | 66 | 15.9 | 24112 ± 247 | 57.9 ± 5.0 | 65.0 ± 2.0 | 64.6 ± 2.4 | 70 | 18 | 16 | 0.0 |
| smart v2 (no adaptive ACO / idle explore / rules) | 63.3 ± 0.5 | 213 | 123 | 58 | 15.5 | 24239 ± 177 | 58.3 ± 2.6 | 63.3 ± 1.2 | 64.3 ± 3.6 | 69 | 25 | 26 | 0.0 |
| smart, no holiday rules | 67.0 ± 1.0 | 225 | 111 | 71 | 16.5 | 24735 ± 237 | 61.7 ± 2.5 | 68.4 ± 2.0 | 65.5 ± 1.1 | 70 | 18 | 16 | 0.0 |
| smart, ignores city events | 64.2 ± 0.5 | 216 | 120 | 60 | 15.8 | 24427 ± 218 | 61.9 ± 5.1 | 64.6 ± 1.4 | 66.2 ± 3.1 | 68 | 16 | 16 | 7.3 |
| smart, ignores quiet zones | 65.8 ± 0.8 | 221 | 115 | 68 | 16.2 | 24476 ± 408 | 58.1 ± 2.8 | 66.8 ± 1.6 | 65.0 ± 2.8 | 69 | 26 | 15 | 1.3 |
| smart, no rider bonuses | 66.9 ± 0.8 | 225 | 111 | 69 | 16.5 | 25041 ± 313 | 62.3 ± 3.3 | 67.7 ± 1.6 | 66.6 ± 3.1 | 71 | 22 | 0 | 0.0 |
| smart (NN+ACO+UCB) | 66.9 ± 1.0 | 225 | 111 | 70 | 16.5 | 24885 ± 154 | 61.5 ± 3.1 | 68.4 ± 2.0 | 65.3 ± 1.4 | 67 | 19 | 16 | 0.0 |

## Demand network vs hidden truth (all zones x 24 h, unseen ordinary week)

| Model | corr | R^2 |
|---|---|---|
| MLP (2 hidden layers) | 0.801 | 0.371 |
| single-layer perceptron | 0.623 | 0.055 |
| MLP, Saturday | 0.755 | 0.110 |
| MLP trained without exploration | 0.751 | 0.273 |

## Van routing with hard constraints (same decoder, 3 seeds)

| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |
|---|---|---|---|---|---|---|
| day | 25 | greedy | 98.9 | 43.9 | 11.0 | 0.00 |
| day | 25 | GA+PMX | 48.5 | 48.5 | 0.0 | 3.18 |
| day | 25 | Ant System | 69.0 | 45.6 | 4.7 | 2.34 |
| day | 25 | Sim. Annealing | 47.8 | 46.1 | 0.3 | 2.91 |
| day | 25 | Tabu | 46.6 | 44.9 | 0.3 | 2.91 |
| deploy | 39 | greedy | 133.3 | 53.3 | 16.0 | 0.00 |
| deploy | 39 | GA+PMX | 122.7 | 46.1 | 15.3 | 3.16 |
| deploy | 39 | Ant System | 124.3 | 42.7 | 16.3 | 3.30 |
| deploy | 39 | Sim. Annealing | 123.5 | 51.8 | 14.3 | 2.37 |
| deploy | 39 | Tabu | 129.5 | 49.5 | 16.0 | 2.68 |
| night | 15 | greedy | 93.6 | 23.6 | 14.0 | 0.00 |
| night | 15 | GA+PMX | 33.7 | 32.1 | 0.3 | 2.52 |
| night | 15 | Ant System | 48.7 | 23.7 | 5.0 | 1.38 |
| night | 15 | Sim. Annealing | 31.8 | 31.8 | 0.0 | 2.24 |
| night | 15 | Tabu | 31.6 | 31.6 | 0.0 | 2.02 |

Exploration reheats (days): [13]

Shortage alerts raised: 4

City events: Ремонт северного моста (days 3-8); Реконструкция квартала у центра (days 10-16); Перекрытие южного моста (days 18-20); Концерт на набережной (days 19-19)
