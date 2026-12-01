# Benchmark results

score = 100 x served share - 0.02 x van km/day - 2 x violations/day (higher is better)


## easy

| Policy | Served % | Van km/day | Violations | Ride min/scooter/day | Score |
|---|---|---|---|---|---|
| NoRebalance (baseline) | 76.0 | 90 | 0 | 32.8 | 74.20 |
| StaticMapLayout (baseline) | 84.7 | 107 | 0 | 36.7 | 82.51 |
| Our agent, greedy van routes | 84.1 | 259 | 0 | 36.6 | 78.88 |
| Our agent (NN + ACO + UCB + GA routes) | 87.2 | 264 | 0 | 38.0 | 81.92 |

## medium

| Policy | Served % | Van km/day | Violations | Ride min/scooter/day | Score |
|---|---|---|---|---|---|
| NoRebalance (baseline) | 61.5 | 116 | 0 | 47.5 | 59.13 |
| StaticMapLayout (baseline) | 65.0 | 125 | 0 | 50.3 | 62.46 |
| Our agent, greedy van routes | 73.4 | 225 | 0 | 57.1 | 68.86 |
| Our agent (NN + ACO + UCB + GA routes) | 76.2 | 234 | 0 | 59.5 | 71.55 |

## hard

| Policy | Served % | Van km/day | Violations | Ride min/scooter/day | Score |
|---|---|---|---|---|---|
| NoRebalance (baseline) | 57.0 | 102 | 0 | 53.7 | 54.94 |
| StaticMapLayout (baseline) | 52.3 | 99 | 0 | 49.3 | 50.36 |
| Our agent, greedy van routes | 66.8 | 173 | 0 | 63.3 | 63.39 |
| Our agent (NN + ACO + UCB + GA routes) | 71.9 | 190 | 0 | 68.4 | 68.08 |
