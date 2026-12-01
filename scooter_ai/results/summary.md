# Results

Evaluation days 7-27 (after the first week). Same city, same random demand for every policy.

| Policy | Served % | Served / day | Lost / day | Van km / day | Van km per 100 rides | Ride min / scooter / day | Served % at new hotspots | Holidays 29.12-3.01: served % | Holidays: van km / day |
|---|---|---|---|---|---|---|---|---|---|
| no rebalancing | 58.2 | 1310 | 942 | 226 | 17.2 | 44.2 | 52.9 | 62.9 | 238 |
| naive history (censored) | 40.9 | 920 | 1332 | 117 | 12.7 | 30.8 | 29.5 | 40.6 | 116 |
| static map layout | 59.9 | 1348 | 904 | 112 | 8.3 | 45.7 | 53.5 | 64.1 | 120 |
| smart, no exploration | 77.4 | 1742 | 510 | 370 | 21.2 | 59.3 | 75.9 | 77.9 | 372 |
| smart, constant eps=5% | 77.7 | 1749 | 503 | 377 | 21.5 | 59.9 | 81.4 | 79.3 | 369 |
| smart v2 (no adaptive ACO / idle explore / rules) | 77.4 | 1742 | 510 | 381 | 21.8 | 59.4 | 78.5 | 79.7 | 380 |
| smart, no holiday rules | 77.7 | 1750 | 502 | 382 | 21.9 | 59.7 | 77.6 | 79.5 | 400 |
| smart (NN+ACO+UCB) | 77.6 | 1748 | 504 | 372 | 21.3 | 59.6 | 78.3 | 79.1 | 364 |

## Demand network vs hidden truth (all zones x 24 h, unseen day)

| Model | corr | R^2 |
|---|---|---|
| MLP (2 hidden layers) | 0.744 | 0.551 |
| single-layer perceptron | 0.619 | 0.378 |
| MLP, Saturday | 0.778 | 0.602 |
| MLP trained without exploration | 0.754 | 0.558 |

## Van routing with hard constraints (same decoder, 3 seeds)

| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |
|---|---|---|---|---|---|---|
| morning | 86 | greedy | 440.7 | 50.7 | 78.0 | 0.00 |
| morning | 86 | GA+PMX | 336.0 | 61.0 | 55.0 | 0.75 |
| morning | 86 | Ant System | 336.5 | 53.1 | 56.7 | 1.25 |
| morning | 86 | Sim. Annealing | 380.1 | 75.1 | 61.0 | 0.62 |
| morning | 86 | Tabu | 331.3 | 61.3 | 54.0 | 0.69 |
| day | 42 | greedy | 260.9 | 25.9 | 47.0 | 0.00 |
| day | 42 | GA+PMX | 158.8 | 30.4 | 25.7 | 0.49 |
| day | 42 | Ant System | 153.4 | 26.7 | 25.3 | 0.60 |
| day | 42 | Sim. Annealing | 149.2 | 30.9 | 23.7 | 0.43 |
| day | 42 | Tabu | 135.3 | 27.0 | 21.7 | 0.42 |
| collect | 117 | greedy | 338.8 | 168.8 | 34.0 | 0.00 |
| collect | 117 | GA+PMX | 258.0 | 164.7 | 18.7 | 1.27 |
| collect | 117 | Ant System | 240.8 | 157.4 | 16.7 | 5.02 |
| collect | 117 | Sim. Annealing | 318.8 | 172.1 | 29.3 | 1.14 |
| collect | 117 | Tabu | 283.9 | 175.6 | 21.7 | 1.47 |
| deploy | 85 | greedy | 142.3 | 142.3 | 0.0 | 0.00 |
| deploy | 85 | GA+PMX | 126.2 | 126.2 | 0.0 | 3.88 |
| deploy | 85 | Ant System | 127.4 | 127.4 | 0.0 | 8.23 |
| deploy | 85 | Sim. Annealing | 139.8 | 139.8 | 0.0 | 4.86 |
| deploy | 85 | Tabu | 139.7 | 139.7 | 0.0 | 5.07 |
| night | 41 | greedy | 156.2 | 11.2 | 29.0 | 0.00 |
| night | 41 | GA+PMX | 120.7 | 14.0 | 21.3 | 1.75 |
| night | 41 | Ant System | 117.8 | 11.1 | 21.3 | 3.68 |
| night | 41 | Sim. Annealing | 120.0 | 13.3 | 21.3 | 1.54 |
| night | 41 | Tabu | 116.2 | 11.2 | 21.0 | 1.43 |

Exploration reheats (days): [25]

Shortage alerts raised: 65

- day 1, slot 0, district A1: stock ran out in 87% of zone-hours, ~13 scooters missing
- day 1, slot 0, district B1: stock ran out in 80% of zone-hours, ~16 scooters missing
- day 1, slot 0, district C1: stock ran out in 78% of zone-hours, ~14 scooters missing
- day 2, slot 0, district A2: stock ran out in 77% of zone-hours, ~17 scooters missing
- day 2, slot 0, district C1: stock ran out in 94% of zone-hours, ~16 scooters missing
- day 2, slot 1, district D4: stock ran out in 75% of zone-hours, ~15 scooters missing
- day 2, slot 2, district D4: stock ran out in 83% of zone-hours, ~19 scooters missing
- day 3, slot 0, district B1: stock ran out in 90% of zone-hours, ~18 scooters missing
- day 4, slot 1, district D4: stock ran out in 78% of zone-hours, ~14 scooters missing
- day 4, slot 2, district A4: stock ran out in 81% of zone-hours, ~21 scooters missing
- day 5, slot 2, district A4: stock ran out in 77% of zone-hours, ~20 scooters missing
- day 5, slot 2, district B4: stock ran out in 85% of zone-hours, ~23 scooters missing
- day 5, slot 2, district C4: stock ran out in 76% of zone-hours, ~19 scooters missing
- day 5, slot 2, district D4: stock ran out in 90% of zone-hours, ~18 scooters missing
- day 6, slot 2, district A4: stock ran out in 80% of zone-hours, ~20 scooters missing