# Benchmark results

score = 100 x served share - 0.02 x van km/day - 2 x violations/day (higher is better)


## easy

| Policy | Served % | Van km/day | Violations | Ride min/scooter/day | Score |
|---|---|---|---|---|---|
| NoRebalance (baseline) | 76.0 | 97 | 0 | 32.8 | 74.07 |
| StaticMapLayout (baseline) | 84.7 | 109 | 0 | 36.7 | 82.48 |
| Our agent, greedy van routes | 84.4 | 259 | 0 | 36.7 | 79.20 |
| Our agent (NN + ACO + UCB + GA routes) | 86.8 | 256 | 0 | 37.8 | 81.64 |

## medium

| Policy | Served % | Van km/day | Violations | Ride min/scooter/day | Score |
|---|---|---|---|---|---|
| NoRebalance (baseline) | 61.4 | 114 | 1 | 47.4 | 57.73 |
| StaticMapLayout (baseline) | 66.5 | 128 | 0 | 51.5 | 62.31 |
| Our agent, greedy van routes | 74.0 | 230 | 0 | 57.5 | 68.30 |
| Our agent (NN + ACO + UCB + GA routes) | 76.3 | 235 | 0 | 59.4 | 70.52 |

## hard

| Policy | Served % | Van km/day | Violations | Ride min/scooter/day | Score |
|---|---|---|---|---|---|
| NoRebalance (baseline) | 58.7 | 102 | 0 | 55.0 | 55.46 |
| StaticMapLayout (baseline) | 54.8 | 103 | 0 | 51.4 | 51.65 |
| Our agent, greedy van routes | 68.9 | 173 | 0 | 65.0 | 64.31 |
| Our agent (NN + ACO + UCB + GA routes) | 71.8 | 190 | 0 | 67.8 | 67.07 |
