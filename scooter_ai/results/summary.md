# Results

Scenario `hard` of the shared benchmark (4 weeks, 7 Dec 2026 - 3 Jan 2027: holidays, 3 new hotspots, 2 bridge closures, a construction site, a concert). Every strategy runs on the same benchmark evaluator, mean ± std over demand seeds [301, 302, 303], evaluation days 8-28.

| Policy | Served % | Served / day | Lost / day | Van km / day | Ride min / scooter / day | Profit / day, ₽ | New hotspots, % | During events, % | Holidays, % | Holidays van km | Quiet-zone excess | Bonuses ₽/day | Violations |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no rebalancing | 56.8 ± 0.3 | 1374 | 1043 | 103 | 53.2 | 208252 ± 1172 | 52.8 ± 1.2 | 55.5 ± 0.6 | 59.5 ± 1.7 | 101 | 53 | 0 | 1.0 |
| naive history (censored) | 56.9 ± 0.3 | 1375 | 1041 | 103 | 53.1 | 207888 ± 1741 | 52.1 ± 1.8 | 55.1 ± 0.5 | 60.3 ± 0.5 | 102 | 59 | 0 | 0.0 |
| static map layout | 52.7 ± 0.3 | 1273 | 1143 | 106 | 49.4 | 192182 ± 911 | 49.2 ± 0.4 | 52.0 ± 0.2 | 53.2 ± 1.0 | 106 | 44 | 0 | 0.0 |
| smart, greedy van routes | 68.2 ± 0.3 | 1648 | 768 | 176 | 64.3 | 241062 ± 1760 | 65.7 ± 1.1 | 66.8 ± 0.2 | 70.9 ± 0.4 | 163 | 47 | 700 | 0.0 |
| smart, no exploration | 71.8 ± 0.4 | 1734 | 682 | 191 | 67.6 | 253673 ± 1396 | 69.2 ± 1.1 | 71.3 ± 0.5 | 72.3 ± 0.5 | 179 | 46 | 741 | 0.0 |
| smart, constant eps=5% | 72.9 ± 0.3 | 1760 | 656 | 192 | 68.7 | 258267 ± 1344 | 70.4 ± 1.5 | 72.5 ± 0.5 | 72.9 ± 0.2 | 173 | 39 | 744 | 0.0 |
| smart v2 (no adaptive ACO / idle explore / rules) | 72.0 ± 0.3 | 1739 | 677 | 198 | 67.8 | 253741 ± 1634 | 68.8 ± 1.3 | 71.1 ± 0.7 | 73.3 ± 0.8 | 192 | 47 | 756 | 0.0 |
| smart, no holiday rules | 72.2 ± 0.2 | 1744 | 672 | 197 | 68.0 | 254540 ± 1448 | 69.3 ± 3.4 | 71.7 ± 0.4 | 72.5 ± 1.1 | 192 | 48 | 738 | 0.0 |
| smart, ignores city events | 70.5 ± 0.6 | 1703 | 713 | 168 | 66.5 | 251900 ± 2551 | 68.3 ± 1.2 | 68.5 ± 1.0 | 72.9 ± 0.4 | 172 | 43 | 731 | 25.3 |
| smart, ignores quiet zones | 70.8 ± 0.2 | 1710 | 706 | 171 | 66.6 | 252412 ± 458 | 66.6 ± 0.6 | 70.1 ± 0.3 | 71.2 ± 0.9 | 156 | 109 | 703 | 20.3 |
| smart, no rider bonuses | 71.9 ± 0.2 | 1738 | 678 | 189 | 67.7 | 255255 ± 1189 | 69.1 ± 1.8 | 71.6 ± 0.3 | 71.8 ± 0.3 | 169 | 44 | 0 | 0.0 |
| smart (NN+ACO+UCB) | 72.0 ± 0.1 | 1740 | 677 | 190 | 67.8 | 254965 ± 962 | 70.1 ± 2.0 | 71.7 ± 0.4 | 71.8 ± 0.7 | 168 | 44 | 734 | 0.0 |

## Demand network vs hidden truth (all zones x 24 h, unseen ordinary week)

| Model | corr | R^2 |
|---|---|---|
| MLP (2 hidden layers) | 0.782 | 0.611 |
| single-layer perceptron | 0.646 | 0.403 |
| MLP, Saturday | 0.769 | 0.590 |
| MLP trained without exploration | 0.794 | 0.630 |

## Van routing with hard constraints (same decoder, 3 seeds)

| Operation | Tasks | Method | Fitness | km | Unserved scooters | sec |
|---|---|---|---|---|---|---|
| morning | 82 | greedy | 480.2 | 30.2 | 90.0 | 0.00 |
| morning | 82 | GA+PMX | 388.1 | 29.8 | 71.7 | 0.40 |
| morning | 82 | Ant System | 384.2 | 27.5 | 71.3 | 0.69 |
| morning | 82 | Sim. Annealing | 430.1 | 45.1 | 77.0 | 0.30 |
| morning | 82 | Tabu | 392.9 | 36.3 | 71.3 | 0.28 |
| day | 41 | greedy | 247.3 | 22.3 | 45.0 | 0.00 |
| day | 41 | GA+PMX | 184.8 | 24.8 | 32.0 | 0.24 |
| day | 41 | Ant System | 176.3 | 23.0 | 30.7 | 0.33 |
| day | 41 | Sim. Annealing | 202.8 | 29.5 | 34.7 | 0.19 |
| day | 41 | Tabu | 188.4 | 26.7 | 32.3 | 0.19 |
| deploy | 80 | greedy | 209.0 | 124.0 | 17.0 | 0.00 |
| deploy | 80 | GA+PMX | 172.1 | 117.1 | 11.0 | 0.51 |
| deploy | 80 | Ant System | 147.5 | 112.5 | 7.0 | 0.71 |
| deploy | 80 | Sim. Annealing | 199.6 | 122.9 | 15.3 | 0.45 |
| deploy | 80 | Tabu | 196.4 | 126.4 | 14.0 | 0.45 |
| night | 37 | greedy | 204.9 | 9.9 | 39.0 | 0.00 |
| night | 37 | GA+PMX | 160.3 | 10.3 | 30.0 | 0.15 |
| night | 37 | Ant System | 164.2 | 10.9 | 30.7 | 0.28 |
| night | 37 | Sim. Annealing | 165.9 | 10.9 | 31.0 | 0.12 |
| night | 37 | Tabu | 177.8 | 11.1 | 33.3 | 0.09 |

Exploration reheats (days): []

Shortage alerts raised: 169

City events: Ремонт северного моста (days 3-8); Реконструкция квартала у центра (days 10-16); Перекрытие южного моста (days 18-20); Концерт на набережной (days 19-19)
