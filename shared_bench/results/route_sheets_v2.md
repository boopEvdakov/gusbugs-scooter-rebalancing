# Shared benchmark v2: allocation plans, route sheets, final metrics

Our solver: Uniform-Cost Search for road paths, nearest-neighbour start, simulated annealing over the stop sequences of all vans. Every route is replayed by the official `benchmark.py` with explicit `edge_ids`. Times use the edge weights of the case's period (traffic). The routes of all 1000 cases are in `results/solutions/`.


## easy_morning_s11

easy, period morning, deadline 180 min. 8 nodes, 7 stations, 2 vans of 10 (empty at the start), 22 scooters to move. Closures: minute 2: n006_n007, n007_n006.

| Method | Complete | Metric 1: time, min | Metric 2: distance, km |
|---|---|---|---|
| greedy (baseline of the set) | True | 35.2 | 22.25 |
| ours, closures known from the input | True | 15.6 | 7.20 |
| ours, closures announced live, re-planning (1 re-plans) | True | 17.8 | 6.30 |
| ours, closures announced live, re-route only (same order of stops) | True | 17.8 | 6.30 |
| ours, closures announced live, **no** re-planning | True | 17.8 | 6.30 |

### Our solution (closures known from the input)

**Final metric 1** (time to complete all tasks): **15.6 min**. **Final metric 2** (total distance): **7.20 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s004 +3, s005 +7, s001 −9, s002 +4, s006 −5 | 5.43 | 15.6 |
| v1 | s003 +8, s000 −8 | 1.77 | 4.7 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s004 +3 | n000 → n004 → n005 | 0.0 | 4.9 | 4.9 | 1.85 | 3 |
| 2 | s005 +7 | n005 → n006 | 4.9 | 7.9 | 3.0 | 0.98 | 10 |
| 3 | s001 −9 | n006 → n002 | 7.9 | 10.7 | 2.9 | 0.95 | 1 |
| 4 | s002 +4 | n002 → n003 | 10.7 | 13.5 | 2.8 | 0.96 | 5 |
| 5 | s006 −5 | n003 → n007 | 13.5 | 15.6 | 2.1 | 0.69 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s003 +8 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 8 |
| 2 | s000 −8 | n004 → n005 → n001 | 0.0 | 4.7 | 4.7 | 1.77 | 0 |

### Our solution when the closures are announced only when they happen (re-planning)

**Final metric 1** (time to complete all tasks): **17.8 min**. **Final metric 2** (total distance): **6.30 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | not used | 0.00 | 0.0 |
| v1 | s003 +8, s000 −8, s004 +3, s005 +7, s001 −9, s002 +4, s006 −5 | 6.30 | 17.8 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s003 +8 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 8 |
| 2 | s000 −8 | n004 → n005 → n001 | 0.0 | 4.7 | 4.7 | 1.77 | 0 |
| 3 | s004 +3 | n001 → n005 | 4.7 | 7.2 | 2.4 | 0.95 | 3 |
| 4 | s005 +7 | n005 → n006 | 7.2 | 10.1 | 3.0 | 0.98 | 10 |
| 5 | s001 −9 | n006 → n002 | 10.1 | 13.0 | 2.8 | 0.95 | 1 |
| 6 | s002 +4 | n002 → n003 | 13.0 | 15.7 | 2.8 | 0.96 | 5 |
| 7 | s006 −5 | n003 → n007 | 15.7 | 17.8 | 2.1 | 0.69 | 0 |

## medium_daytime_s110

medium, period daytime, deadline 420 min. 24 nodes, 20 stations, 3 vans of 10 (empty at the start), 48 scooters to move. Closures: minute 2: n019_n020, n020_n019.

| Method | Complete | Metric 1: time, min | Metric 2: distance, km |
|---|---|---|---|
| greedy (baseline of the set) | True | 53.2 | 61.17 |
| ours, closures known from the input | True | 18.6 | 24.28 |
| ours, closures announced live, re-planning (1 re-plans) | True | 24.2 | 23.24 |
| ours, closures announced live, re-route only (same order of stops) | True | 23.1 | 23.62 |
| ours, closures announced live, **no** re-planning | rejected by the evaluator: v2: invalid or closed edge n019_n020 at minute 15.49 | — | — |

### Our solution (closures known from the input)

**Final metric 1** (time to complete all tasks): **18.6 min**. **Final metric 2** (total distance): **24.28 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s007 +6, s011 −3, s012 −3, s013 +8, s010 −8 | 7.65 | 15.8 |
| v1 | s017 +5, s012 −1, s014 −4, s018 +8, s019 +2, s009 −7, s008 −3 | 8.06 | 16.3 |
| v2 | s015 +6, s016 −3, s004 +4, s005 −2, s006 +5, s001 −10, s002 +4, s001 −1, s000 −3 | 8.57 | 18.6 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s007 +6 | n010 → n009 | 0.0 | 1.9 | 1.9 | 0.95 | 6 |
| 2 | s011 −3 | n009 → n008 → n007 → n013 | 1.9 | 6.1 | 4.2 | 2.25 | 3 |
| 3 | s012 −3 | n013 → n014 | 6.1 | 7.5 | 1.4 | 0.87 | 0 |
| 4 | s013 +8 | n014 → n015 | 7.5 | 9.9 | 2.4 | 0.96 | 8 |
| 5 | s010 −8 | n015 → n014 → n013 → n012 | 9.9 | 15.8 | 5.9 | 2.62 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s017 +5 | n021 → n020 | 0.0 | 1.7 | 1.7 | 0.92 | 5 |
| 2 | s012 −1 | n020 → n014 | 1.7 | 4.0 | 2.3 | 1.02 | 4 |
| 3 | s014 −4 | n014 → n015 → n016 | 4.0 | 8.1 | 4.1 | 1.91 | 0 |
| 4 | s018 +8 | n016 → n022 | 8.1 | 10.0 | 1.9 | 0.95 | 8 |
| 5 | s019 +2 | n022 → n023 | 10.0 | 11.8 | 1.7 | 0.88 | 10 |
| 6 | s009 −7 | n023 → n017 → n011 | 11.8 | 15.0 | 3.2 | 1.68 | 3 |
| 7 | s008 −3 | n011 → n010 | 15.0 | 16.3 | 1.4 | 0.70 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s015 +6 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 6 |
| 2 | s016 −3 | n018 → n019 | 0.0 | 2.0 | 2.0 | 0.79 | 3 |
| 3 | s004 +4 | n019 → n013 → n012 → n006 | 2.0 | 7.1 | 5.1 | 2.33 | 7 |
| 4 | s005 −2 | n006 → n007 | 7.1 | 8.8 | 1.7 | 1.00 | 5 |
| 5 | s006 +5 | n007 → n008 | 8.8 | 10.4 | 1.6 | 0.77 | 10 |
| 6 | s001 −10 | n008 → n002 | 10.4 | 12.2 | 1.8 | 0.92 | 0 |
| 7 | s002 +4 | n002 → n003 | 12.2 | 14.7 | 2.4 | 1.00 | 4 |
| 8 | s001 −1 | n003 → n002 | 14.7 | 17.0 | 2.3 | 1.00 | 3 |
| 9 | s000 −3 | n002 → n001 | 17.0 | 18.6 | 1.6 | 0.76 | 0 |

### Our solution when the closures are announced only when they happen (re-planning)

**Final metric 1** (time to complete all tasks): **24.2 min**. **Final metric 2** (total distance): **23.24 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s007 +6, s002 +4, s001 −10, s006 +5, s001 −1, s012 −4, s017 +5, s013 +5, s008 −3, s009 −7 | 11.88 | 24.2 |
| v1 | s018 +8, s019 +2, s014 −4, s013 +3, s005 −2, s000 −3, s004 +4, s010 −8 | 9.69 | 19.4 |
| v2 | s015 +6, s016 −3, s011 −3 | 1.67 | 3.6 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s007 +6 | n010 → n009 | 0.0 | 1.9 | 1.9 | 0.95 | 6 |
| 2 | s002 +4 | n009 → n003 | 1.9 | 3.6 | 1.7 | 0.86 | 10 |
| 3 | s001 −10 | n003 → n002 | 3.6 | 5.9 | 2.3 | 1.00 | 0 |
| 4 | s006 +5 | n002 → n008 | 5.9 | 8.3 | 2.3 | 0.92 | 5 |
| 5 | s001 −1 | n008 → n002 | 8.3 | 10.1 | 1.8 | 0.92 | 4 |
| 6 | s012 −4 | n002 → n008 → n014 | 10.1 | 14.3 | 4.2 | 1.91 | 0 |
| 7 | s017 +5 | n014 → n020 | 14.3 | 16.0 | 1.7 | 1.02 | 5 |
| 8 | s013 +5 | n020 → n021 → n015 | 16.0 | 19.1 | 3.1 | 1.90 | 10 |
| 9 | s008 −3 | n015 → n009 → n010 | 19.1 | 22.5 | 3.4 | 1.70 | 7 |
| 10 | s009 −7 | n010 → n011 | 22.5 | 24.2 | 1.7 | 0.70 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s018 +8 | n021 → n022 | 0.0 | 1.6 | 1.6 | 0.80 | 8 |
| 2 | s019 +2 | n022 → n023 | 1.6 | 3.3 | 1.7 | 0.88 | 10 |
| 3 | s014 −4 | n023 → n017 → n016 | 3.3 | 6.8 | 3.5 | 1.59 | 6 |
| 4 | s013 +3 | n016 → n015 | 6.8 | 8.7 | 2.0 | 0.95 | 9 |
| 5 | s005 −2 | n015 → n009 → n008 → n007 | 8.7 | 13.1 | 4.3 | 2.31 | 7 |
| 6 | s000 −3 | n007 → n001 | 13.1 | 14.4 | 1.3 | 0.81 | 4 |
| 7 | s004 +4 | n001 → n000 → n006 | 14.4 | 18.0 | 3.6 | 1.69 | 8 |
| 8 | s010 −8 | n006 → n012 | 18.0 | 19.4 | 1.5 | 0.66 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s015 +6 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 6 |
| 2 | s016 −3 | n018 → n019 | 0.0 | 2.0 | 2.0 | 0.79 | 3 |
| 3 | s011 −3 | n019 → n013 | 2.0 | 3.6 | 1.6 | 0.88 | 0 |

## hard_evening_s11

hard, period evening, deadline 300 min. 64 nodes, 52 stations, 5 vans of 10 (empty at the start), 66 scooters to move. Closures: minute 2: n061_n062, n062_n061, minute 7: n052_n053, n053_n052.

| Method | Complete | Metric 1: time, min | Metric 2: distance, km |
|---|---|---|---|
| greedy (baseline of the set) | True | 154.0 | 252.58 |
| ours, closures known from the input | True | 53.5 | 72.03 |
| ours, closures announced live, re-planning (2 re-plans) | True | 52.6 | 63.06 |
| ours, closures announced live, re-route only (same order of stops) | True | 48.1 | 67.78 |
| ours, closures announced live, **no** re-planning | rejected by the evaluator: v3: invalid or closed edge n052_n053 at minute 16.17 | — | — |

### Our solution (closures known from the input)

**Final metric 1** (time to complete all tasks): **53.5 min**. **Final metric 2** (total distance): **72.03 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s036 +4, s044 +1, s045 −1, s038 −1, s030 +2, s023 +3, s017 −1, s019 −2, s001 −1, s000 −4 | 13.74 | 41.7 |
| v1 | s035 +2, s051 +2, s029 +4, s022 +1, s016 −5, s028 +1, s027 −1, s034 −2, s025 +5, s014 +3, s020 −8, s015 −1, s010 +2, s004 −3 | 19.04 | 53.5 |
| v2 | s024 +2, s018 +3, s026 −4, s033 +2, s042 +2, s050 −2, s043 −2, s011 −1 | 14.91 | 45.7 |
| v3 | s046 +1, s031 −1, s040 +5, s049 +4, s048 −6, s047 −3, s039 +2, s032 +1, s021 −3 | 12.34 | 38.6 |
| v4 | s013 +1, s012 +4, s008 +3, s009 +2, s002 −1, s003 −3, s004 −6, s005 +4, s011 −2, s006 −2 | 12.00 | 36.7 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s036 +4 | n041 → n049 → n048 | 0.0 | 4.5 | 4.5 | 1.45 | 4 |
| 2 | s044 +1 | n048 → n056 | 4.5 | 6.9 | 2.4 | 0.99 | 5 |
| 3 | s045 −1 | n056 → n057 | 6.9 | 8.7 | 1.8 | 0.72 | 4 |
| 4 | s038 −1 | n057 → n049 → n050 | 8.7 | 13.4 | 4.7 | 1.63 | 3 |
| 5 | s030 +2 | n050 → n049 → n048 → n040 | 13.4 | 19.7 | 6.3 | 2.19 | 5 |
| 6 | s023 +3 | n040 → n032 | 19.7 | 22.9 | 3.1 | 0.95 | 8 |
| 7 | s017 −1 | n032 → n024 | 22.9 | 25.2 | 2.3 | 0.67 | 7 |
| 8 | s019 −2 | n024 → n025 → n026 | 25.2 | 30.3 | 5.1 | 1.48 | 5 |
| 9 | s001 −1 | n026 → n018 → n017 → n009 → n001 | 30.3 | 39.3 | 8.9 | 2.87 | 4 |
| 10 | s000 −4 | n001 → n000 | 39.3 | 41.7 | 2.4 | 0.79 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s035 +2 | n055 → n047 | 0.0 | 1.8 | 1.8 | 0.75 | 2 |
| 2 | s051 +2 | n047 → n055 → n063 | 1.8 | 5.4 | 3.6 | 1.42 | 4 |
| 3 | s029 +4 | n063 → n055 → n047 → n039 | 5.4 | 12.2 | 6.8 | 2.31 | 8 |
| 4 | s022 +1 | n039 → n031 | 12.2 | 14.3 | 2.2 | 0.91 | 9 |
| 5 | s016 −5 | n031 → n030 → n022 | 14.3 | 18.0 | 3.7 | 1.42 | 4 |
| 6 | s028 +1 | n022 → n030 → n038 | 18.0 | 23.1 | 5.0 | 1.50 | 5 |
| 7 | s027 −1 | n038 → n037 | 23.1 | 25.3 | 2.2 | 0.82 | 4 |
| 8 | s034 −2 | n037 → n045 | 25.3 | 27.1 | 1.8 | 0.70 | 2 |
| 9 | s025 +5 | n045 → n037 → n036 → n035 | 27.1 | 34.1 | 7.0 | 2.38 | 7 |
| 10 | s014 +3 | n035 → n027 → n019 | 34.1 | 39.5 | 5.5 | 1.82 | 10 |
| 11 | s020 −8 | n019 → n027 | 39.5 | 41.7 | 2.2 | 0.90 | 2 |
| 12 | s015 −1 | n027 → n019 → n020 | 41.7 | 46.4 | 4.7 | 1.80 | 1 |
| 13 | s010 +2 | n020 → n012 | 46.4 | 48.9 | 2.5 | 0.79 | 3 |
| 14 | s004 −3 | n012 → n004 → n005 | 48.9 | 53.5 | 4.5 | 1.52 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s024 +2 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 2 |
| 2 | s018 +3 | n033 → n025 | 0.0 | 3.0 | 3.0 | 0.81 | 5 |
| 3 | s026 −4 | n025 → n026 → n027 → n028 → n036 | 3.0 | 14.1 | 11.1 | 3.48 | 1 |
| 4 | s033 +2 | n036 → n044 | 14.1 | 16.7 | 2.6 | 0.76 | 3 |
| 5 | s042 +2 | n044 → n045 → n046 → n054 | 16.7 | 24.3 | 7.6 | 2.53 | 5 |
| 6 | s050 −2 | n054 → n062 | 24.3 | 26.8 | 2.6 | 0.96 | 3 |
| 7 | s043 −2 | n062 → n063 → n055 | 26.8 | 31.5 | 4.7 | 1.67 | 1 |
| 8 | s011 −1 | n055 → n047 → n039 → n038 → n030 → n022 → n014 | 31.5 | 45.7 | 14.2 | 4.70 | 0 |

Route sheet **v3**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s046 +1 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 1 |
| 2 | s031 −1 | n058 → n050 → n042 | 0.0 | 5.1 | 5.1 | 1.63 | 0 |
| 3 | s040 +5 | n042 → n043 → n051 → n052 | 5.1 | 11.7 | 6.7 | 2.51 | 5 |
| 4 | s049 +4 | n052 → n060 → n061 | 11.7 | 19.0 | 7.3 | 2.03 | 9 |
| 5 | s048 −6 | n061 → n060 | 19.0 | 22.8 | 3.8 | 1.04 | 3 |
| 6 | s047 −3 | n060 → n059 | 22.8 | 25.4 | 2.6 | 0.92 | 0 |
| 7 | s039 +2 | n059 → n051 | 25.4 | 28.8 | 3.5 | 0.96 | 2 |
| 8 | s032 +1 | n051 → n043 | 28.8 | 31.0 | 2.2 | 0.75 | 3 |
| 9 | s021 −3 | n043 → n035 → n036 → n028 | 31.0 | 38.6 | 7.5 | 2.50 | 0 |

Route sheet **v4**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s013 +1 | n020 → n019 → n018 → n017 | 0.0 | 7.5 | 7.5 | 2.68 | 1 |
| 2 | s012 +4 | n017 → n016 | 7.5 | 9.7 | 2.2 | 0.73 | 5 |
| 3 | s008 +3 | n016 → n017 → n009 | 9.7 | 13.8 | 4.1 | 1.44 | 8 |
| 4 | s009 +2 | n009 → n010 | 13.8 | 16.6 | 2.8 | 0.85 | 10 |
| 5 | s002 −1 | n010 → n002 → n003 | 16.6 | 21.7 | 5.0 | 1.57 | 9 |
| 6 | s003 −3 | n003 → n004 | 21.7 | 25.1 | 3.4 | 0.98 | 6 |
| 7 | s004 −6 | n004 → n005 | 25.1 | 27.7 | 2.6 | 0.72 | 0 |
| 8 | s005 +4 | n005 → n006 | 27.7 | 29.6 | 1.9 | 0.75 | 4 |
| 9 | s011 −2 | n006 → n014 | 29.6 | 31.9 | 2.2 | 0.69 | 2 |
| 10 | s006 −2 | n014 → n015 → n007 | 31.9 | 36.7 | 4.8 | 1.59 | 0 |

### Our solution when the closures are announced only when they happen (re-planning)

**Final metric 1** (time to complete all tasks): **52.6 min**. **Final metric 2** (total distance): **63.06 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s032 +1, s031 −1, s036 +4, s030 +2, s023 +3, s017 −1, s013 +1, s001 −1, s000 −4, s002 −1, s003 −3 | 13.97 | 43.1 |
| v1 | s051 +2, s043 −2, s042 +2, s035 +2, s029 +4, s028 +1, s022 +1, s016 −5, s005 +4, s004 −9 | 10.68 | 32.7 |
| v2 | s024 +2, s018 +3, s020 −5, s009 +2, s008 +3, s012 +4, s019 −2, s021 −3, s015 −1, s010 +2, s011 −3, s006 −2 | 16.37 | 52.6 |
| v3 | s046 +1, s045 −1, s044 +1, s038 −1, s039 +2, s040 +5, s034 −2, s049 +4, s048 −6, s047 −3 | 11.15 | 32.9 |
| v4 | s014 +3, s025 +5, s020 −3, s026 −4, s033 +2, s027 −1, s050 −2 | 10.89 | 32.6 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s032 +1 | n041 → n042 → n043 | 0.0 | 4.8 | 4.8 | 1.58 | 1 |
| 2 | s031 −1 | n043 → n042 | 4.8 | 7.2 | 2.4 | 0.87 | 0 |
| 3 | s036 +4 | n042 → n041 → n049 → n048 | 7.2 | 13.9 | 6.7 | 2.16 | 4 |
| 4 | s030 +2 | n048 → n040 | 13.9 | 15.9 | 2.0 | 0.81 | 6 |
| 5 | s023 +3 | n040 → n032 | 15.9 | 19.0 | 3.1 | 0.95 | 9 |
| 6 | s017 −1 | n032 → n024 | 19.0 | 21.3 | 2.3 | 0.67 | 8 |
| 7 | s013 +1 | n024 → n025 → n017 | 21.3 | 26.3 | 5.0 | 1.51 | 9 |
| 8 | s001 −1 | n017 → n009 → n001 | 26.3 | 30.3 | 4.1 | 1.40 | 8 |
| 9 | s000 −4 | n001 → n000 | 30.3 | 32.8 | 2.4 | 0.79 | 4 |
| 10 | s002 −1 | n000 → n001 → n002 → n003 | 32.8 | 39.6 | 6.9 | 2.25 | 3 |
| 11 | s003 −3 | n003 → n004 | 39.6 | 43.1 | 3.5 | 0.98 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s051 +2 | n055 → n063 | 0.0 | 1.8 | 1.8 | 0.67 | 2 |
| 2 | s043 −2 | n063 → n055 | 1.8 | 4.0 | 2.2 | 0.67 | 0 |
| 3 | s042 +2 | n055 → n054 | 4.0 | 7.3 | 3.3 | 0.94 | 2 |
| 4 | s035 +2 | n054 → n055 → n047 | 7.3 | 12.1 | 4.9 | 1.69 | 4 |
| 5 | s029 +4 | n047 → n039 | 12.1 | 15.0 | 2.9 | 0.89 | 8 |
| 6 | s028 +1 | n039 → n038 | 15.0 | 17.1 | 2.1 | 0.68 | 9 |
| 7 | s022 +1 | n038 → n030 → n031 | 17.1 | 21.7 | 4.6 | 1.40 | 10 |
| 8 | s016 −5 | n031 → n030 → n022 | 21.7 | 25.4 | 3.7 | 1.42 | 5 |
| 9 | s005 +4 | n022 → n014 → n006 | 25.4 | 30.5 | 5.1 | 1.57 | 9 |
| 10 | s004 −9 | n006 → n005 | 30.5 | 32.7 | 2.3 | 0.75 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s024 +2 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 2 |
| 2 | s018 +3 | n033 → n025 | 0.0 | 3.0 | 3.0 | 0.81 | 5 |
| 3 | s020 −5 | n025 → n026 → n027 | 3.0 | 8.6 | 5.6 | 1.71 | 0 |
| 4 | s009 +2 | n027 → n026 → n018 → n010 | 8.6 | 15.8 | 7.2 | 2.40 | 2 |
| 5 | s008 +3 | n010 → n009 | 15.8 | 18.6 | 2.8 | 0.85 | 5 |
| 6 | s012 +4 | n009 → n017 → n016 | 18.6 | 22.7 | 4.1 | 1.44 | 9 |
| 7 | s019 −2 | n016 → n017 → n018 → n026 | 22.7 | 30.0 | 7.3 | 2.20 | 7 |
| 8 | s021 −3 | n026 → n027 → n028 | 30.0 | 36.0 | 6.0 | 1.90 | 4 |
| 9 | s015 −1 | n028 → n020 | 36.0 | 39.6 | 3.6 | 1.02 | 3 |
| 10 | s010 +2 | n020 → n012 | 39.6 | 42.1 | 2.5 | 0.79 | 5 |
| 11 | s011 −3 | n012 → n013 → n014 | 42.1 | 47.8 | 5.7 | 1.66 | 2 |
| 12 | s006 −2 | n014 → n015 → n007 | 47.8 | 52.6 | 4.8 | 1.59 | 0 |

Route sheet **v3**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s046 +1 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 1 |
| 2 | s045 −1 | n058 → n057 | 0.0 | 3.0 | 3.0 | 0.95 | 0 |
| 3 | s044 +1 | n057 → n056 | 3.0 | 5.5 | 2.5 | 0.72 | 1 |
| 4 | s038 −1 | n056 → n057 → n049 → n050 | 5.5 | 12.0 | 6.5 | 2.35 | 0 |
| 5 | s039 +2 | n050 → n051 | 12.0 | 14.1 | 2.1 | 0.83 | 2 |
| 6 | s040 +5 | n051 → n052 | 14.1 | 16.2 | 2.1 | 0.89 | 7 |
| 7 | s034 −2 | n052 → n044 → n045 | 16.2 | 21.3 | 5.1 | 1.71 | 5 |
| 8 | s049 +4 | n045 → n053 → n061 | 21.3 | 26.5 | 5.3 | 1.74 | 9 |
| 9 | s048 −6 | n061 → n060 | 26.5 | 30.3 | 3.8 | 1.04 | 3 |
| 10 | s047 −3 | n060 → n059 | 30.3 | 32.9 | 2.6 | 0.92 | 0 |

Route sheet **v4**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s014 +3 | n020 → n019 | 0.0 | 2.2 | 2.2 | 0.90 | 3 |
| 2 | s025 +5 | n019 → n027 → n035 | 2.2 | 7.5 | 5.2 | 1.82 | 8 |
| 3 | s020 −3 | n035 → n027 | 7.5 | 10.7 | 3.2 | 0.92 | 5 |
| 4 | s026 −4 | n027 → n028 → n036 | 10.7 | 16.2 | 5.5 | 1.77 | 1 |
| 5 | s033 +2 | n036 → n044 | 16.2 | 18.8 | 2.6 | 0.76 | 3 |
| 6 | s027 −1 | n044 → n036 → n037 | 18.8 | 23.4 | 4.6 | 1.49 | 2 |
| 7 | s050 −2 | n037 → n045 → n046 → n054 → n062 | 23.4 | 32.6 | 9.2 | 3.23 | 0 |
