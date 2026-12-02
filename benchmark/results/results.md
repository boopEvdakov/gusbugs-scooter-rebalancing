# Benchmark results

score = 100 x served share - 0.02 x van km/day - 2 x violations/day - 0.02 x quiet-zone excess/day (higher is better). Total time = time to complete all tasks of an operation (the slowest van), mean over all operations with vans. Profit uses illustrative tariffs.


## easy

| Policy | Served % | Van km/day | Violations | Total time, min (mean / worst) | Ride min/scooter/day | Profit/day, RUB | Score |
|---|---|---|---|---|---|---|---|
| NoRebalance (baseline) | 77.8 | 71 | 0 | 116 / 119 | 13.9 | 29,175 | 76.33 |
| StaticMapLayout (baseline) | 81.5 | 62 | 0 | 114 / 117 | 14.6 | 31,362 | 80.29 |
| Our agent, greedy van routes | 81.3 | 168 | 0 | 115 / 120 | 14.5 | 22,605 | 77.90 |
| Our agent, no re-planning after road incidents | 81.0 | 137 | 2 | 113 / 128 | 14.5 | 24,474 | 77.65 |
| Our agent (NN + ACO + UCB + SA routes + re-planning) | 81.2 | 133 | 0 | 111 / 118 | 14.6 | 24,967 | 78.52 |

## medium

| Policy | Served % | Van km/day | Violations | Total time, min (mean / worst) | Ride min/scooter/day | Profit/day, RUB | Score |
|---|---|---|---|---|---|---|---|
| NoRebalance (baseline) | 59.7 | 53 | 1 | 112 / 120 | 16.9 | 33,431 | 57.82 |
| StaticMapLayout (baseline) | 60.6 | 54 | 1 | 111 / 120 | 17.1 | 33,783 | 58.89 |
| Our agent, greedy van routes | 68.9 | 126 | 0 | 111 / 120 | 19.6 | 33,150 | 65.60 |
| Our agent, no re-planning after road incidents | 71.0 | 120 | 1 | 103 / 125 | 20.2 | 35,088 | 67.89 |
| Our agent (NN + ACO + UCB + SA routes + re-planning) | 71.1 | 115 | 0 | 108 / 120 | 20.1 | 35,448 | 68.32 |

## hard

| Policy | Served % | Van km/day | Violations | Total time, min (mean / worst) | Ride min/scooter/day | Profit/day, RUB | Score |
|---|---|---|---|---|---|---|---|
| NoRebalance (baseline) | 56.5 | 47 | 0 | 113 / 119 | 14.0 | 22,507 | 55.14 |
| StaticMapLayout (baseline) | 58.5 | 45 | 0 | 110 / 119 | 14.5 | 23,431 | 57.36 |
| Our agent, greedy van routes | 64.8 | 81 | 0 | 109 / 120 | 16.2 | 23,421 | 62.86 |
| Our agent, no re-planning after road incidents | 67.3 | 72 | 0 | 105 / 120 | 16.8 | 25,380 | 65.49 |
| Our agent (NN + ACO + UCB + SA routes + re-planning) | 67.6 | 67 | 0 | 104 / 120 | 16.9 | 25,884 | 65.86 |
