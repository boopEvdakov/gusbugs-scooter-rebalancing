# Results

Evaluation days 7-27 (after the first week). Same city, same random demand for every policy.

| Policy | Served % | Served / day | Lost / day | Van km / day | Van km per 100 rides | Ride min / scooter / day | Served % at new hotspots | Holidays 29.12-3.01: served % | Holidays: van km / day |
|---|---|---|---|---|---|---|---|---|---|
| no rebalancing | 58.2 | 1310 | 942 | 226 | 17.2 | 44.2 | 52.9 | 62.9 | 238 |
| naive history (censored) | 40.9 | 920 | 1332 | 117 | 12.7 | 30.8 | 29.5 | 40.6 | 116 |
| static map layout | 59.9 | 1348 | 904 | 112 | 8.3 | 45.7 | 53.5 | 64.1 | 120 |
| smart, no exploration | 77.6 | 1747 | 505 | 360 | 20.6 | 59.6 | 73.0 | 78.3 | 332 |
| smart, constant eps=5% | 77.4 | 1744 | 508 | 381 | 21.8 | 59.6 | 80.7 | 77.4 | 373 |
| smart v2 (no adaptive ACO / idle explore / rules) | 77.6 | 1747 | 505 | 372 | 21.3 | 59.5 | 74.9 | 79.7 | 371 |
| smart, no holiday rules | 77.6 | 1748 | 504 | 380 | 21.8 | 59.5 | 75.8 | 77.4 | 370 |
| smart (NN+ACO+UCB) | 77.6 | 1747 | 505 | 374 | 21.4 | 59.5 | 77.6 | 77.2 | 349 |

## Demand network vs hidden truth (all zones x 24 h, unseen day)

| Model | corr | R^2 |
|---|---|---|
| MLP (2 hidden layers) | 0.745 | 0.553 |
| single-layer perceptron | 0.624 | 0.385 |
| MLP, Saturday | 0.772 | 0.595 |
| MLP trained without exploration | 0.792 | 0.626 |

## Van routing with hard constraints (same decoder, 3 seeds)

| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |
|---|---|---|---|---|---|---|
| morning | 84 | greedy | 331.3 | 56.3 | 55.0 | 0.00 |
| morning | 84 | GA+PMX | 301.3 | 52.9 | 49.7 | 0.70 |
| morning | 84 | Ant System | 301.8 | 53.4 | 49.7 | 1.18 |
| morning | 84 | Sim. Annealing | 324.3 | 54.3 | 54.0 | 0.50 |
| morning | 84 | Tabu | 294.1 | 55.8 | 47.7 | 0.58 |
| day | 44 | greedy | 291.1 | 36.1 | 51.0 | 0.00 |
| day | 44 | GA+PMX | 164.5 | 36.2 | 25.7 | 0.35 |
| day | 44 | Ant System | 142.6 | 25.9 | 23.3 | 1.98 |
| day | 44 | Sim. Annealing | 156.1 | 32.8 | 24.7 | 1.73 |
| day | 44 | Tabu | 145.8 | 29.1 | 23.3 | 0.46 |
| collect | 114 | greedy | 154.2 | 154.2 | 0.0 | 0.00 |
| collect | 114 | GA+PMX | 141.8 | 141.8 | 0.0 | 1.28 |
| collect | 114 | Ant System | 137.7 | 137.7 | 0.0 | 1.73 |
| collect | 114 | Sim. Annealing | 154.2 | 154.2 | 0.0 | 1.12 |
| collect | 114 | Tabu | 153.6 | 153.6 | 0.0 | 1.16 |
| deploy | 83 | greedy | 149.8 | 149.8 | 0.0 | 0.00 |
| deploy | 83 | GA+PMX | 126.2 | 126.2 | 0.0 | 0.95 |
| deploy | 83 | Ant System | 126.6 | 126.6 | 0.0 | 1.22 |
| deploy | 83 | Sim. Annealing | 140.6 | 140.6 | 0.0 | 0.87 |
| deploy | 83 | Tabu | 146.3 | 146.3 | 0.0 | 0.82 |
| night | 38 | greedy | 149.4 | 14.4 | 27.0 | 0.00 |
| night | 38 | GA+PMX | 125.4 | 15.4 | 22.0 | 0.23 |
| night | 38 | Ant System | 120.6 | 12.3 | 21.7 | 0.47 |
| night | 38 | Sim. Annealing | 117.7 | 14.4 | 20.7 | 0.18 |
| night | 38 | Tabu | 120.9 | 14.2 | 21.3 | 0.16 |

Exploration reheats (days): [24, 25, 27]

Shortage alerts raised: 61

- day 1, slot 0, district A3: stock ran out in 88% of zone-hours, ~7 scooters missing
- day 1, slot 0, district B1: stock ran out in 100% of zone-hours, ~14 scooters missing
- day 1, slot 1, district A1: stock ran out in 80% of zone-hours, ~12 scooters missing
- day 2, slot 0, district A4: stock ran out in 82% of zone-hours, ~18 scooters missing
- day 2, slot 1, district A4: stock ran out in 79% of zone-hours, ~15 scooters missing
- day 4, slot 0, district A4: stock ran out in 100% of zone-hours, ~19 scooters missing
- day 4, slot 2, district A4: stock ran out in 83% of zone-hours, ~19 scooters missing
- day 4, slot 2, district D2: stock ran out in 78% of zone-hours, ~22 scooters missing
- day 5, slot 2, district B1: stock ran out in 77% of zone-hours, ~20 scooters missing
- day 5, slot 2, district D4: stock ran out in 81% of zone-hours, ~22 scooters missing
- day 6, slot 1, district A1: stock ran out in 84% of zone-hours, ~25 scooters missing
- day 6, slot 1, district A2: stock ran out in 92% of zone-hours, ~24 scooters missing
- day 6, slot 1, district B1: stock ran out in 100% of zone-hours, ~27 scooters missing
- day 6, slot 2, district A1: stock ran out in 83% of zone-hours, ~37 scooters missing
- day 6, slot 2, district D2: stock ran out in 82% of zone-hours, ~27 scooters missing