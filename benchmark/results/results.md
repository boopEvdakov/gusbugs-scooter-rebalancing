# Benchmark results

score = 100 x served share - 0.02 x van km/day - 2 x violations/day - 0.02 x quiet-zone excess/day (higher is better). Total time = time to complete all tasks of an operation (the slowest van), mean over all operations with vans. Profit uses illustrative tariffs.


## easy

| Policy | Served % | Van km/day | Violations | Total time, min (mean / worst) | Ride min/scooter/day | Profit/day, RUB | Score |
|---|---|---|---|---|---|---|---|
| NoRebalance (baseline) | 77.8 | 71 | 0 | 116 / 119 | 13.9 | 29,175 | 76.33 |
| StaticMapLayout (baseline) | 81.5 | 62 | 0 | 114 / 117 | 14.6 | 31,362 | 80.29 |
| Our agent, greedy van routes | 81.3 | 168 | 0 | 115 / 120 | 14.5 | 22,605 | 77.90 |
| Our agent, no re-planning after road incidents | 81.3 | 152 | 2 | 111 / 126 | 14.6 | 23,589 | 77.71 |
| Our agent (NN + ACO + UCB + GA routes + re-planning) | 80.7 | 148 | 0 | 108 / 119 | 14.5 | 23,657 | 77.73 |

## medium

| Policy | Served % | Van km/day | Violations | Total time, min (mean / worst) | Ride min/scooter/day | Profit/day, RUB | Score |
|---|---|---|---|---|---|---|---|
| NoRebalance (baseline) | 59.7 | 53 | 1 | 112 / 120 | 16.9 | 33,431 | 57.82 |
| StaticMapLayout (baseline) | 60.6 | 54 | 1 | 111 / 120 | 17.1 | 33,783 | 58.89 |
| Our agent, greedy van routes | 66.7 | 111 | 0 | 111 / 120 | 18.9 | 32,809 | 63.86 |
| Our agent, no re-planning after road incidents | 71.0 | 113 | 0 | 107 / 120 | 20.1 | 35,208 | 68.28 |
| Our agent (NN + ACO + UCB + GA routes + re-planning) | 70.8 | 113 | 0 | 108 / 120 | 20.1 | 35,387 | 67.93 |

## hard

| Policy | Served % | Van km/day | Violations | Total time, min (mean / worst) | Ride min/scooter/day | Profit/day, RUB | Score |
|---|---|---|---|---|---|---|---|
| NoRebalance (baseline) | 56.5 | 47 | 0 | 113 / 119 | 14.0 | 22,507 | 55.14 |
| StaticMapLayout (baseline) | 58.5 | 45 | 0 | 110 / 119 | 14.5 | 23,431 | 57.36 |
| Our agent, greedy van routes | 64.8 | 81 | 0 | 109 / 120 | 16.2 | 23,421 | 62.86 |
| Our agent, no re-planning after road incidents | 66.5 | 70 | 0 | 100 / 120 | 16.6 | 24,872 | 64.57 |
| Our agent (NN + ACO + UCB + GA routes + re-planning) | 66.5 | 70 | 0 | 100 / 120 | 16.6 | 25,065 | 64.70 |
