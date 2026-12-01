# Results

Evaluation days 7-27 (after the first week). Same city, same random demand for every policy.

| Policy | Served % | Served / day | Lost / day | Van km / day | Van km per 100 rides | Ride min / scooter / day | Served % at new hotspots |
|---|---|---|---|---|---|---|---|
| no rebalancing | 56.2 | 1293 | 1008 | 223 | 17.2 | 43.6 | 47.3 |
| naive history (censored) | 40.1 | 923 | 1378 | 118 | 12.7 | 30.9 | 28.8 |
| static map layout | 57.3 | 1319 | 982 | 109 | 8.3 | 44.6 | 47.7 |
| smart, no exploration | 76.8 | 1767 | 534 | 375 | 21.2 | 60.3 | 73.2 |
| smart, constant eps=5% | 76.8 | 1767 | 534 | 375 | 21.2 | 60.3 | 72.1 |
| smart (NN+ACO+UCB) | 77.1 | 1774 | 527 | 376 | 21.2 | 60.2 | 74.7 |

## Demand network vs hidden truth (all zones x 24 h, unseen day)

| Model | corr | R^2 |
|---|---|---|
| MLP (2 hidden layers) | 0.779 | 0.599 |
| single-layer perceptron | 0.631 | 0.388 |
| MLP, Saturday | 0.783 | 0.612 |
| MLP trained without exploration | 0.801 | 0.640 |

## Van routing with hard constraints (same decoder, 3 seeds)

| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |
|---|---|---|---|---|---|---|
| morning | 84 | greedy | 331.3 | 56.3 | 55.0 | 0.00 |
| morning | 84 | GA+PMX | 301.3 | 52.9 | 49.7 | 0.54 |
| morning | 84 | Ant System | 301.8 | 53.4 | 49.7 | 1.20 |
| morning | 84 | Sim. Annealing | 324.3 | 54.3 | 54.0 | 0.53 |
| morning | 84 | Tabu | 294.1 | 55.8 | 47.7 | 0.56 |
| day | 47 | greedy | 241.7 | 31.7 | 42.0 | 0.00 |
| day | 47 | GA+PMX | 180.4 | 33.8 | 29.3 | 0.34 |
| day | 47 | Ant System | 173.2 | 29.9 | 28.7 | 0.65 |
| day | 47 | Sim. Annealing | 180.6 | 35.6 | 29.0 | 0.32 |
| day | 47 | Tabu | 168.3 | 31.6 | 27.3 | 0.32 |
| collect | 116 | greedy | 237.1 | 147.1 | 18.0 | 0.00 |
| collect | 116 | GA+PMX | 182.2 | 155.6 | 5.3 | 0.84 |
| collect | 116 | Ant System | 176.0 | 156.0 | 4.0 | 1.93 |
| collect | 116 | Sim. Annealing | 224.9 | 156.5 | 13.7 | 1.11 |
| collect | 116 | Tabu | 210.6 | 160.6 | 10.0 | 1.10 |
| deploy | 82 | greedy | 132.3 | 132.3 | 0.0 | 0.00 |
| deploy | 82 | GA+PMX | 125.0 | 125.0 | 0.0 | 0.98 |
| deploy | 82 | Ant System | 128.7 | 128.7 | 0.0 | 1.34 |
| deploy | 82 | Sim. Annealing | 132.3 | 132.3 | 0.0 | 1.01 |
| deploy | 82 | Tabu | 130.2 | 130.2 | 0.0 | 0.91 |
| night | 34 | greedy | 129.0 | 14.0 | 23.0 | 0.00 |
| night | 34 | GA+PMX | 79.3 | 14.3 | 13.0 | 0.25 |
| night | 34 | Ant System | 83.7 | 12.0 | 14.3 | 0.52 |
| night | 34 | Sim. Annealing | 69.2 | 12.5 | 11.3 | 0.22 |
| night | 34 | Tabu | 71.6 | 13.3 | 11.7 | 0.21 |

Exploration reheats (days): [17]
