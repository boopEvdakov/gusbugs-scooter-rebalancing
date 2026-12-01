# Results

Scenario `hard` of the shared benchmark (4 weeks, 7 Dec 2026 - 3 Jan 2027: holidays, 3 new hotspots, 2 bridge closures, a construction site, a concert). Every strategy runs on the same benchmark evaluator, mean ± std over demand seeds [301, 302, 303], evaluation days 8-28.

| Policy | Served % | Served / day | Lost / day | Van km / day | Ride min / scooter / day | Profit / day, ₽ | New hotspots, % | During events, % | Holidays, % | Holidays van km | Quiet-zone excess | Bonuses ₽/day | Violations |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no rebalancing | 55.9 ± 1.1 | 188 | 148 | 49 | 13.7 | 21655 ± 412 | 50.6 ± 2.5 | 55.6 ± 1.8 | 57.3 ± 2.3 | 49 | 26 | 0 | 0.0 |
| naive history (censored) | 52.2 ± 0.4 | 175 | 161 | 40 | 12.7 | 20163 ± 195 | 47.1 ± 0.7 | 52.4 ± 1.5 | 52.4 ± 3.1 | 40 | 28 | 0 | 0.0 |
| static map layout | 56.4 ± 0.5 | 190 | 146 | 47 | 13.8 | 22024 ± 128 | 50.8 ± 4.7 | 56.4 ± 1.9 | 57.4 ± 2.7 | 47 | 12 | 0 | 0.0 |
| smart, greedy van routes | 62.6 ± 1.2 | 210 | 126 | 70 | 15.4 | 22749 ± 439 | 54.3 ± 3.6 | 62.9 ± 1.5 | 62.5 ± 2.1 | 68 | 18 | 17 | 0.0 |
| smart, no exploration | 61.9 ± 1.1 | 208 | 128 | 59 | 15.2 | 23164 ± 99 | 54.7 ± 4.9 | 62.1 ± 1.4 | 63.2 ± 3.2 | 61 | 25 | 18 | 0.0 |
| smart, constant eps=5% | 64.8 ± 1.5 | 218 | 118 | 68 | 15.9 | 23924 ± 385 | 59.6 ± 1.9 | 64.8 ± 2.1 | 66.3 ± 1.6 | 71 | 18 | 16 | 0.0 |
| smart v2 (no adaptive ACO / idle explore / rules) | 62.8 ± 1.1 | 211 | 125 | 57 | 15.4 | 23908 ± 150 | 58.4 ± 2.6 | 63.1 ± 2.1 | 63.7 ± 2.4 | 63 | 20 | 24 | 0.0 |
| smart, no holiday rules | 64.4 ± 1.2 | 216 | 120 | 61 | 15.8 | 24225 ± 284 | 58.9 ± 1.7 | 65.1 ± 2.0 | 64.0 ± 2.7 | 62 | 22 | 17 | 0.0 |
| smart, ignores city events | 63.8 ± 0.8 | 214 | 121 | 61 | 15.7 | 24091 ± 181 | 58.9 ± 3.6 | 64.6 ± 1.8 | 64.2 ± 1.9 | 65 | 18 | 17 | 2.7 |
| smart, ignores quiet zones | 64.4 ± 1.4 | 216 | 119 | 61 | 15.8 | 24379 ± 241 | 59.6 ± 1.9 | 64.7 ± 2.3 | 64.9 ± 3.0 | 70 | 22 | 14 | 2.3 |
| smart, no rider bonuses | 65.6 ± 0.4 | 220 | 116 | 65 | 16.1 | 24655 ± 236 | 62.6 ± 2.3 | 65.6 ± 1.4 | 67.3 ± 2.0 | 73 | 21 | 0 | 0.0 |
| smart (NN+ACO+UCB) | 64.8 ± 1.2 | 218 | 118 | 62 | 16.0 | 24519 ± 410 | 60.0 ± 2.2 | 65.1 ± 2.0 | 65.6 ± 2.2 | 63 | 22 | 17 | 0.0 |

## Demand network vs hidden truth (all zones x 24 h, unseen ordinary week)

| Model | corr | R^2 |
|---|---|---|
| MLP (2 hidden layers) | 0.797 | 0.437 |
| single-layer perceptron | 0.615 | 0.146 |
| MLP, Saturday | 0.747 | 0.214 |
| MLP trained without exploration | 0.748 | 0.173 |

## Van routing with hard constraints (same decoder, 3 seeds)

| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |
|---|---|---|---|---|---|---|
| day | 26 | greedy | 119.2 | 49.2 | 14.0 | 0.00 |
| day | 26 | GA+PMX | 72.7 | 49.4 | 4.7 | 0.64 |
| day | 26 | Ant System | 62.1 | 48.8 | 2.7 | 0.46 |
| day | 26 | Sim. Annealing | 49.2 | 49.2 | 0.0 | 0.67 |
| day | 26 | Tabu | 52.4 | 49.1 | 0.7 | 0.58 |
| deploy | 46 | greedy | 182.8 | 52.8 | 26.0 | 0.00 |
| deploy | 46 | GA+PMX | 169.7 | 46.4 | 24.7 | 0.51 |
| deploy | 46 | Ant System | 173.3 | 46.7 | 25.3 | 0.59 |
| deploy | 46 | Sim. Annealing | 170.4 | 50.4 | 24.0 | 0.47 |
| deploy | 46 | Tabu | 171.7 | 48.4 | 24.7 | 0.46 |
| night | 16 | greedy | 39.6 | 29.6 | 2.0 | 0.00 |
| night | 16 | GA+PMX | 29.3 | 29.3 | 0.0 | 0.51 |
| night | 16 | Ant System | 30.9 | 30.9 | 0.0 | 0.30 |
| night | 16 | Sim. Annealing | 29.2 | 29.2 | 0.0 | 0.48 |
| night | 16 | Tabu | 29.2 | 29.2 | 0.0 | 0.41 |

Exploration reheats (days): [20, 27]

Shortage alerts raised: 2

City events: Ремонт северного моста (days 3-8); Реконструкция квартала у центра (days 10-16); Перекрытие южного моста (days 18-20); Концерт на набережной (days 19-19)
