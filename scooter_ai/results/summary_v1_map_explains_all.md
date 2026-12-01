# Results

Evaluation days 7-27 (after the first week). Same city, same random demand for every policy.

| Policy | Served % | Served / day | Lost / day | Van km / day | Van km per 100 rides | Ride min / scooter / day | Served % at new hotspot |
|---|---|---|---|---|---|---|---|
| no rebalancing | 61.8 | 1193 | 738 | 213 | 17.9 | 40.1 | 46.7 |
| static (avg demand) | 34.7 | 671 | 1260 | 93 | 13.9 | 22.4 | 13.5 |
| smart, no exploration | 82.0 | 1584 | 347 | 334 | 21.1 | 54.3 | 73.4 |
| smart, constant eps=5% | 81.1 | 1565 | 365 | 333 | 21.3 | 53.5 | 81.0 |
| smart (NN+ACO+UCB) | 81.4 | 1572 | 358 | 345 | 21.9 | 53.7 | 72.5 |

## Demand network vs hidden truth (all zones x 24 h, unseen day)

| Model | corr | R^2 |
|---|---|---|
| MLP (2 hidden layers) | 0.927 | 0.857 |
| single-layer perceptron | 0.727 | 0.491 |
| MLP, Saturday | 0.927 | 0.859 |
| MLP trained without exploration | 0.931 | 0.860 |

## Van routing with hard constraints (same decoder, 3 seeds)

| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |
|---|---|---|---|---|---|---|
| morning | 91 | greedy | 387.5 | 52.5 | 67.0 | 0.00 |
| morning | 91 | GA+PMX | 322.3 | 55.7 | 53.3 | 0.43 |
| morning | 91 | Ant System | 311.5 | 53.2 | 51.7 | 0.77 |
| morning | 91 | Sim. Annealing | 376.3 | 62.9 | 62.7 | 0.35 |
| morning | 91 | Tabu | 349.3 | 60.9 | 57.7 | 0.37 |
| day | 46 | greedy | 249.6 | 29.6 | 44.0 | 0.00 |
| day | 46 | GA+PMX | 165.9 | 35.9 | 26.0 | 0.22 |
| day | 46 | Ant System | 146.9 | 28.6 | 23.7 | 0.39 |
| day | 46 | Sim. Annealing | 182.5 | 39.2 | 28.7 | 0.17 |
| day | 46 | Tabu | 143.6 | 32.0 | 22.3 | 0.19 |
| collect | 113 | greedy | 177.8 | 162.8 | 3.0 | 0.00 |
| collect | 113 | GA+PMX | 163.0 | 163.0 | 0.0 | 0.73 |
| collect | 113 | Ant System | 176.7 | 161.7 | 3.0 | 1.07 |
| collect | 113 | Sim. Annealing | 176.5 | 163.2 | 2.7 | 0.61 |
| collect | 113 | Tabu | 176.4 | 164.8 | 2.3 | 0.62 |
| deploy | 78 | greedy | 140.9 | 140.9 | 0.0 | 0.00 |
| deploy | 78 | GA+PMX | 125.2 | 125.2 | 0.0 | 0.57 |
| deploy | 78 | Ant System | 124.4 | 124.4 | 0.0 | 0.74 |
| deploy | 78 | Sim. Annealing | 138.5 | 138.5 | 0.0 | 0.45 |
| deploy | 78 | Tabu | 134.1 | 134.1 | 0.0 | 0.47 |
| night | 34 | greedy | 157.9 | 12.9 | 29.0 | 0.00 |
| night | 34 | GA+PMX | 93.3 | 15.0 | 15.7 | 0.14 |
| night | 34 | Ant System | 96.3 | 13.0 | 16.7 | 0.25 |
| night | 34 | Sim. Annealing | 102.2 | 13.9 | 17.7 | 0.08 |
| night | 34 | Tabu | 87.5 | 12.5 | 15.0 | 0.10 |

Exploration reheats (days): []
