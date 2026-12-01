# Shared benchmark v2: allocation plans, route sheets, final metrics

Our solver: Uniform-Cost Search for road paths, nearest-neighbour start, simulated annealing over the stop sequences of all vans. Every route is replayed by the official `benchmark.py` with explicit `edge_ids`. Times use the edge weights of the case's period (traffic). The routes of all 1000 cases are in `results/solutions/`.


## easy_morning_s11

easy, period morning, deadline 180 min. 8 nodes, 7 stations, 2 vans of 10 (empty at the start), 22 scooters to move. Closures: minute 2: n006_n007, n007_n006.

| Method | Complete | Metric 1: time, min | Metric 2: distance, km |
|---|---|---|---|
| greedy (baseline of the set) | True | 35.2 | 22.25 |
| ours, closures known from the input | True | 17.8 | 6.30 |
| ours, closures announced live, re-planning (1 re-plans) | True | 12.4 | 7.20 |
| ours, closures announced live, **no** re-planning | True | 12.4 | 7.20 |

### Our solution (closures known from the input)

**Final metric 1** (time to complete all tasks): **17.8 min**. **Final metric 2** (total distance): **6.30 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | not used | 0.00 | 0.0 |
| v1 | s003 +8, s004 +2, s000 −8, s004 +1, s005 +7, s001 −9, s002 +4, s006 −5 | 6.30 | 17.8 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s003 +8 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 8 |
| 2 | s004 +2 | n004 → n005 | 0.0 | 1.8 | 1.8 | 0.82 | 10 |
| 3 | s000 −8 | n005 → n001 | 1.8 | 4.7 | 2.9 | 0.95 | 2 |
| 4 | s004 +1 | n001 → n005 | 4.7 | 7.2 | 2.4 | 0.95 | 3 |
| 5 | s005 +7 | n005 → n006 | 7.2 | 10.1 | 3.0 | 0.98 | 10 |
| 6 | s001 −9 | n006 → n002 | 10.1 | 13.0 | 2.8 | 0.95 | 1 |
| 7 | s002 +4 | n002 → n003 | 13.0 | 15.7 | 2.8 | 0.96 | 5 |
| 8 | s006 −5 | n003 → n007 | 15.7 | 17.8 | 2.1 | 0.69 | 0 |

### Our solution when the closures are announced only when they happen (re-planning)

**Final metric 1** (time to complete all tasks): **12.4 min**. **Final metric 2** (total distance): **7.20 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s003 +8, s000 −8 | 2.80 | 7.8 |
| v1 | s004 +3, s005 +7, s001 −9, s002 +4, s006 −5 | 4.40 | 12.4 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s003 +8 | n000 → n004 | 0.0 | 3.1 | 3.1 | 1.03 | 8 |
| 2 | s000 −8 | n004 → n005 → n001 | 3.1 | 7.8 | 4.7 | 1.77 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s004 +3 | n004 → n005 | 0.0 | 1.8 | 1.8 | 0.82 | 3 |
| 2 | s005 +7 | n005 → n006 | 1.8 | 4.8 | 3.0 | 0.98 | 10 |
| 3 | s001 −9 | n006 → n002 | 4.8 | 7.6 | 2.8 | 0.95 | 1 |
| 4 | s002 +4 | n002 → n003 | 7.6 | 10.4 | 2.8 | 0.96 | 5 |
| 5 | s006 −5 | n003 → n007 | 10.4 | 12.4 | 2.1 | 0.69 | 0 |

## medium_daytime_s110

medium, period daytime, deadline 420 min. 24 nodes, 20 stations, 3 vans of 10 (empty at the start), 48 scooters to move. Closures: minute 2: n019_n020, n020_n019.

| Method | Complete | Metric 1: time, min | Metric 2: distance, km |
|---|---|---|---|
| greedy (baseline of the set) | True | 53.2 | 61.17 |
| ours, closures known from the input | True | 23.7 | 25.31 |
| ours, closures announced live, re-planning (1 re-plans) | True | 21.9 | 21.18 |
| ours, closures announced live, **no** re-planning | rejected by the evaluator: v2: invalid or closed edge n019_n020 at minute 5.41 | — | — |

### Our solution (closures known from the input)

**Final metric 1** (time to complete all tasks): **23.7 min**. **Final metric 2** (total distance): **25.31 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s018 +8, s014 −4, s006 +5, s005 −2, s000 −3, s004 +4, s010 −8, s015 +6, s016 −3, s011 −3 | 12.01 | 23.7 |
| v1 | s013 +8, s019 +2, s009 −7, s008 −3, s007 +6, s002 +4, s001 −10 | 8.71 | 17.1 |
| v2 | s017 +5, s012 −4, s001 −1 | 4.59 | 10.2 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s018 +8 | n010 → n016 → n022 | 0.0 | 4.2 | 4.2 | 1.93 | 8 |
| 2 | s014 −4 | n022 → n016 | 4.2 | 5.8 | 1.7 | 0.95 | 4 |
| 3 | s006 +5 | n016 → n015 → n009 → n008 | 5.8 | 10.6 | 4.7 | 2.49 | 9 |
| 4 | s005 −2 | n008 → n007 | 10.6 | 12.1 | 1.5 | 0.77 | 7 |
| 5 | s000 −3 | n007 → n001 | 12.1 | 13.4 | 1.3 | 0.81 | 4 |
| 6 | s004 +4 | n001 → n000 → n006 | 13.4 | 17.0 | 3.6 | 1.69 | 8 |
| 7 | s010 −8 | n006 → n012 | 17.0 | 18.5 | 1.5 | 0.66 | 0 |
| 8 | s015 +6 | n012 → n018 | 18.5 | 20.2 | 1.7 | 1.04 | 6 |
| 9 | s016 −3 | n018 → n019 | 20.2 | 22.1 | 2.0 | 0.79 | 3 |
| 10 | s011 −3 | n019 → n013 | 22.1 | 23.7 | 1.6 | 0.88 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s013 +8 | n021 → n015 | 0.0 | 1.6 | 1.6 | 0.98 | 8 |
| 2 | s019 +2 | n015 → n016 → n017 → n023 | 1.6 | 6.6 | 5.0 | 2.54 | 10 |
| 3 | s009 −7 | n023 → n017 → n011 | 6.6 | 9.8 | 3.2 | 1.68 | 3 |
| 4 | s008 −3 | n011 → n010 | 9.8 | 11.2 | 1.3 | 0.70 | 0 |
| 5 | s007 +6 | n010 → n009 | 11.2 | 13.1 | 1.9 | 0.95 | 6 |
| 6 | s002 +4 | n009 → n003 | 13.1 | 14.8 | 1.7 | 0.86 | 10 |
| 7 | s001 −10 | n003 → n002 | 14.8 | 17.1 | 2.3 | 1.00 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s017 +5 | n018 → n019 → n020 | 0.0 | 3.9 | 3.9 | 1.66 | 5 |
| 2 | s012 −4 | n020 → n014 | 3.9 | 6.2 | 2.3 | 1.02 | 1 |
| 3 | s001 −1 | n014 → n008 → n002 | 6.2 | 10.2 | 4.1 | 1.91 | 0 |

### Our solution when the closures are announced only when they happen (re-planning)

**Final metric 1** (time to complete all tasks): **21.9 min**. **Final metric 2** (total distance): **21.18 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s007 +6, s002 +4, s001 −10 | 2.81 | 5.9 |
| v1 | s018 +8, s014 −4, s008 −3, s013 +8, s012 −4, s006 +5, s001 −1, s000 −3, s005 −2, s004 +4, s010 −8 | 10.53 | 21.9 |
| v2 | s015 +6, s016 −3, s011 −3, s017 +5, s019 +2, s009 −7 | 7.84 | 14.7 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s007 +6 | n010 → n009 | 0.0 | 1.9 | 1.9 | 0.95 | 6 |
| 2 | s002 +4 | n009 → n003 | 1.9 | 3.6 | 1.7 | 0.86 | 10 |
| 3 | s001 −10 | n003 → n002 | 3.6 | 5.9 | 2.3 | 1.00 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s018 +8 | n021 → n022 | 0.0 | 1.6 | 1.6 | 0.80 | 8 |
| 2 | s014 −4 | n022 → n016 | 1.6 | 3.2 | 1.6 | 0.95 | 4 |
| 3 | s008 −3 | n016 → n010 | 3.2 | 5.1 | 1.8 | 0.98 | 1 |
| 4 | s013 +8 | n010 → n009 → n015 | 5.1 | 8.8 | 3.7 | 1.70 | 9 |
| 5 | s012 −4 | n015 → n014 | 8.8 | 10.9 | 2.1 | 0.96 | 5 |
| 6 | s006 +5 | n014 → n008 | 10.9 | 13.1 | 2.2 | 0.99 | 10 |
| 7 | s001 −1 | n008 → n002 | 13.1 | 15.0 | 1.8 | 0.92 | 9 |
| 8 | s000 −3 | n002 → n001 | 15.0 | 16.5 | 1.6 | 0.76 | 6 |
| 9 | s005 −2 | n001 → n007 | 16.5 | 18.2 | 1.6 | 0.81 | 4 |
| 10 | s004 +4 | n007 → n006 | 18.2 | 20.5 | 2.3 | 1.00 | 8 |
| 11 | s010 −8 | n006 → n012 | 20.5 | 21.9 | 1.5 | 0.66 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s015 +6 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 6 |
| 2 | s016 −3 | n018 → n019 | 0.0 | 2.0 | 2.0 | 0.79 | 3 |
| 3 | s011 −3 | n019 → n013 | 2.0 | 3.6 | 1.6 | 0.88 | 0 |
| 4 | s017 +5 | n013 → n014 → n020 | 3.6 | 6.7 | 3.1 | 1.89 | 5 |
| 5 | s019 +2 | n020 → n021 → n022 → n023 | 6.7 | 11.5 | 4.8 | 2.60 | 7 |
| 6 | s009 −7 | n023 → n017 → n011 | 11.5 | 14.7 | 3.2 | 1.68 | 0 |

## hard_evening_s11

hard, period evening, deadline 300 min. 64 nodes, 52 stations, 5 vans of 10 (empty at the start), 66 scooters to move. Closures: minute 2: n061_n062, n062_n061, minute 7: n052_n053, n053_n052.

| Method | Complete | Metric 1: time, min | Metric 2: distance, km |
|---|---|---|---|
| greedy (baseline of the set) | True | 154.0 | 252.58 |
| ours, closures known from the input | True | 59.3 | 62.39 |
| ours, closures announced live, re-planning (2 re-plans) | True | 71.6 | 74.76 |
| ours, closures announced live, **no** re-planning | rejected by the evaluator: v3: invalid or closed edge n062_n061 at minute 31.24 | — | — |

### Our solution (closures known from the input)

**Final metric 1** (time to complete all tasks): **59.3 min**. **Final metric 2** (total distance): **62.39 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s030 +2, s023 +3, s017 −1, s012 +4, s008 +1, s001 −1, s000 −4, s002 −1, s003 −3 | 9.59 | 29.9 |
| v1 | s035 +2, s029 +4, s016 −5, s011 −1 | 4.70 | 14.2 |
| v2 | s024 +2, s031 −1, s038 −1, s036 +4, s044 +1, s045 −1, s018 +3, s019 −2, s020 −5, s013 +1, s008 +2, s009 +2, s010 +2, s011 −2, s005 +4, s004 −9 | 19.34 | 59.3 |
| v3 | s046 +1, s039 +2, s032 +1, s040 +5, s047 −3, s048 −6, s049 +4, s034 −2, s033 +2, s021 −3, s015 −1 | 13.16 | 39.7 |
| v4 | s014 +3, s020 −3, s025 +5, s026 −4, s027 −1, s042 +2, s050 −2, s051 +2, s043 −2, s028 +1, s022 +1, s006 −2 | 15.60 | 45.7 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s030 +2 | n041 → n040 | 0.0 | 2.4 | 2.4 | 0.95 | 2 |
| 2 | s023 +3 | n040 → n032 | 2.4 | 5.5 | 3.1 | 0.95 | 5 |
| 3 | s017 −1 | n032 → n024 | 5.5 | 7.8 | 2.3 | 0.67 | 4 |
| 4 | s012 +4 | n024 → n016 | 7.8 | 10.8 | 3.0 | 0.87 | 8 |
| 5 | s008 +1 | n016 → n017 → n009 | 10.8 | 14.9 | 4.1 | 1.44 | 9 |
| 6 | s001 −1 | n009 → n001 | 14.9 | 17.2 | 2.3 | 0.69 | 8 |
| 7 | s000 −4 | n001 → n000 | 17.2 | 19.6 | 2.4 | 0.79 | 4 |
| 8 | s002 −1 | n000 → n001 → n002 → n003 | 19.6 | 26.5 | 6.9 | 2.25 | 3 |
| 9 | s003 −3 | n003 → n004 | 26.5 | 29.9 | 3.4 | 0.98 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s035 +2 | n055 → n047 | 0.0 | 1.8 | 1.8 | 0.75 | 2 |
| 2 | s029 +4 | n047 → n039 | 1.8 | 4.6 | 2.9 | 0.89 | 6 |
| 3 | s016 −5 | n039 → n038 → n030 → n022 | 4.6 | 11.4 | 6.8 | 2.18 | 1 |
| 4 | s011 −1 | n022 → n014 | 11.4 | 14.2 | 2.8 | 0.88 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s024 +2 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 2 |
| 2 | s031 −1 | n033 → n041 → n042 | 0.0 | 4.6 | 4.6 | 1.50 | 1 |
| 3 | s038 −1 | n042 → n050 | 4.6 | 6.5 | 1.9 | 0.81 | 0 |
| 4 | s036 +4 | n050 → n049 → n048 | 6.5 | 10.8 | 4.3 | 1.38 | 4 |
| 5 | s044 +1 | n048 → n056 | 10.8 | 13.2 | 2.4 | 0.99 | 5 |
| 6 | s045 −1 | n056 → n057 | 13.2 | 15.0 | 1.8 | 0.72 | 4 |
| 7 | s018 +3 | n057 → n049 → n041 → n033 → n025 | 15.0 | 25.6 | 10.6 | 3.30 | 7 |
| 8 | s019 −2 | n025 → n026 | 25.6 | 28.1 | 2.6 | 0.75 | 5 |
| 9 | s020 −5 | n026 → n027 | 28.1 | 31.2 | 3.0 | 0.96 | 0 |
| 10 | s013 +1 | n027 → n026 → n018 → n017 | 31.2 | 38.8 | 7.6 | 2.43 | 1 |
| 11 | s008 +2 | n017 → n009 | 38.8 | 40.6 | 1.8 | 0.71 | 3 |
| 12 | s009 +2 | n009 → n010 | 40.6 | 43.4 | 2.8 | 0.85 | 5 |
| 13 | s010 +2 | n010 → n011 → n012 | 43.4 | 49.1 | 5.7 | 1.84 | 7 |
| 14 | s011 −2 | n012 → n013 → n014 | 49.1 | 54.8 | 5.7 | 1.66 | 5 |
| 15 | s005 +4 | n014 → n006 | 54.8 | 57.1 | 2.3 | 0.69 | 9 |
| 16 | s004 −9 | n006 → n005 | 57.1 | 59.3 | 2.2 | 0.75 | 0 |

Route sheet **v3**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s046 +1 | same node | 0.0 | 0.0 | 0.0 | 0.00 | 1 |
| 2 | s039 +2 | n058 → n050 → n051 | 0.0 | 4.8 | 4.8 | 1.65 | 3 |
| 3 | s032 +1 | n051 → n043 | 4.8 | 7.0 | 2.2 | 0.75 | 4 |
| 4 | s040 +5 | n043 → n051 → n052 | 7.0 | 11.4 | 4.3 | 1.64 | 9 |
| 5 | s047 −3 | n052 → n051 → n059 | 11.4 | 16.5 | 5.1 | 1.85 | 6 |
| 6 | s048 −6 | n059 → n060 | 16.5 | 19.1 | 2.6 | 0.92 | 0 |
| 7 | s049 +4 | n060 → n061 | 19.1 | 22.8 | 3.7 | 1.04 | 4 |
| 8 | s034 −2 | n061 → n053 → n045 | 22.8 | 27.8 | 5.0 | 1.74 | 2 |
| 9 | s033 +2 | n045 → n044 | 27.8 | 31.0 | 3.2 | 0.96 | 4 |
| 10 | s021 −3 | n044 → n036 → n028 | 31.0 | 36.1 | 5.1 | 1.59 | 1 |
| 11 | s015 −1 | n028 → n020 | 36.1 | 39.7 | 3.6 | 1.02 | 0 |

Route sheet **v4**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s014 +3 | n020 → n019 | 0.0 | 2.2 | 2.2 | 0.90 | 3 |
| 2 | s020 −3 | n019 → n027 | 2.2 | 4.5 | 2.2 | 0.90 | 0 |
| 3 | s025 +5 | n027 → n035 | 4.5 | 7.5 | 3.0 | 0.92 | 5 |
| 4 | s026 −4 | n035 → n036 | 7.5 | 9.8 | 2.4 | 0.95 | 1 |
| 5 | s027 −1 | n036 → n037 | 9.8 | 12.2 | 2.4 | 0.73 | 0 |
| 6 | s042 +2 | n037 → n045 → n046 → n054 | 12.2 | 18.8 | 6.6 | 2.27 | 2 |
| 7 | s050 −2 | n054 → n062 | 18.8 | 21.4 | 2.6 | 0.96 | 0 |
| 8 | s051 +2 | n062 → n063 | 21.4 | 23.9 | 2.5 | 1.00 | 2 |
| 9 | s043 −2 | n063 → n055 | 23.9 | 26.1 | 2.2 | 0.67 | 0 |
| 10 | s028 +1 | n055 → n047 → n039 → n038 | 26.1 | 32.8 | 6.7 | 2.32 | 1 |
| 11 | s022 +1 | n038 → n030 → n031 | 32.8 | 37.4 | 4.6 | 1.40 | 2 |
| 12 | s006 −2 | n031 → n023 → n015 → n007 | 37.4 | 45.7 | 8.3 | 2.58 | 0 |

### Our solution when the closures are announced only when they happen (re-planning)

**Final metric 1** (time to complete all tasks): **71.6 min**. **Final metric 2** (total distance): **74.76 km**. Complete: yes, unmet target: 0.

Allocation plan:

| Van | Stations (+ pick up / − drop) | km | finishes at, min |
|---|---|---|---|
| v0 | s024 +2, s030 +2, s023 +3, s017 −1, s018 +3, s013 +1, s019 −2, s020 −8, s032 +1, s039 +2, s047 −3, s044 +1, s045 −1 | 14.52 | 44.9 |
| v1 | s042 +2, s035 +2, s029 +4, s016 −5, s011 −3, s005 +4, s003 −3, s002 −1, s009 +2, s008 +3, s046 +1, s048 −6 | 19.09 | 58.9 |
| v2 | s036 +4, s038 −1, s031 −1, s025 +5, s027 −1, s028 +1, s022 +1, s043 −2, s051 +2, s050 −2, s049 +4, s034 −2, s015 −1, s010 +2, s004 −9 | 24.39 | 71.6 |
| v3 | s040 +5, s033 +2, s026 −4, s021 −3, s014 +3, s012 +4, s000 −4, s001 −1, s006 −2 | 16.76 | 50.1 |
| v4 | not used | 0.00 | 0.0 |

Route sheet **v0**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s024 +2 | n041 → n033 | 0.0 | 2.9 | 2.9 | 0.79 | 2 |
| 2 | s030 +2 | n033 → n041 → n040 | 2.9 | 7.4 | 4.5 | 1.74 | 4 |
| 3 | s023 +3 | n040 → n032 | 7.4 | 10.5 | 3.1 | 0.95 | 7 |
| 4 | s017 −1 | n032 → n024 | 10.5 | 12.8 | 2.3 | 0.67 | 6 |
| 5 | s018 +3 | n024 → n025 | 12.8 | 15.4 | 2.6 | 0.73 | 9 |
| 6 | s013 +1 | n025 → n017 | 15.4 | 17.8 | 2.4 | 0.78 | 10 |
| 7 | s019 −2 | n017 → n018 → n026 | 17.8 | 22.8 | 5.0 | 1.47 | 8 |
| 8 | s020 −8 | n026 → n027 | 22.8 | 25.8 | 3.0 | 0.96 | 0 |
| 9 | s032 +1 | n027 → n035 → n043 | 25.8 | 30.6 | 4.8 | 1.64 | 1 |
| 10 | s039 +2 | n043 → n051 | 30.6 | 32.9 | 2.3 | 0.75 | 3 |
| 11 | s047 −3 | n051 → n059 | 32.9 | 35.6 | 2.8 | 0.96 | 0 |
| 12 | s044 +1 | n059 → n058 → n057 → n056 | 35.6 | 43.1 | 7.5 | 2.36 | 1 |
| 13 | s045 −1 | n056 → n057 | 43.1 | 44.9 | 1.8 | 0.72 | 0 |

Route sheet **v1**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s042 +2 | n055 → n054 | 0.0 | 3.3 | 3.3 | 0.94 | 2 |
| 2 | s035 +2 | n054 → n055 → n047 | 3.3 | 8.1 | 4.9 | 1.69 | 4 |
| 3 | s029 +4 | n047 → n039 | 8.1 | 11.0 | 2.9 | 0.89 | 8 |
| 4 | s016 −5 | n039 → n038 → n030 → n022 | 11.0 | 17.8 | 6.8 | 2.18 | 3 |
| 5 | s011 −3 | n022 → n014 | 17.8 | 20.6 | 2.8 | 0.88 | 0 |
| 6 | s005 +4 | n014 → n006 | 20.6 | 22.8 | 2.3 | 0.69 | 4 |
| 7 | s003 −3 | n006 → n005 → n004 | 22.8 | 27.2 | 4.3 | 1.47 | 1 |
| 8 | s002 −1 | n004 → n003 | 27.2 | 29.6 | 2.5 | 0.98 | 0 |
| 9 | s009 +2 | n003 → n002 → n010 | 29.6 | 35.4 | 5.7 | 1.57 | 2 |
| 10 | s008 +3 | n010 → n009 | 35.4 | 38.2 | 2.8 | 0.85 | 5 |
| 11 | s046 +1 | n009 → n017 → n025 → n033 → n041 → n049 → n050 → n058 | 38.2 | 54.4 | 16.2 | 5.34 | 6 |
| 12 | s048 −6 | n058 → n059 → n060 | 54.4 | 58.9 | 4.5 | 1.61 | 0 |

Route sheet **v2**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s036 +4 | n033 → n041 → n049 → n048 | 0.0 | 6.7 | 6.7 | 2.24 | 4 |
| 2 | s038 −1 | n048 → n049 → n050 | 6.7 | 11.2 | 4.6 | 1.38 | 3 |
| 3 | s031 −1 | n050 → n042 | 11.2 | 13.6 | 2.4 | 0.81 | 2 |
| 4 | s025 +5 | n042 → n043 → n035 | 13.6 | 18.2 | 4.6 | 1.59 | 7 |
| 5 | s027 −1 | n035 → n036 → n037 | 18.2 | 22.9 | 4.8 | 1.68 | 6 |
| 6 | s028 +1 | n037 → n038 | 22.9 | 25.0 | 2.1 | 0.82 | 7 |
| 7 | s022 +1 | n038 → n030 → n031 | 25.0 | 29.7 | 4.6 | 1.40 | 8 |
| 8 | s043 −2 | n031 → n039 → n047 → n055 | 29.7 | 36.1 | 6.4 | 2.55 | 6 |
| 9 | s051 +2 | n055 → n063 | 36.1 | 37.9 | 1.8 | 0.67 | 8 |
| 10 | s050 −2 | n063 → n062 | 37.9 | 40.3 | 2.4 | 1.00 | 6 |
| 11 | s049 +4 | n062 → n054 → n053 → n061 | 40.3 | 49.6 | 9.3 | 2.92 | 10 |
| 12 | s034 −2 | n061 → n053 → n045 | 49.6 | 54.6 | 5.0 | 1.74 | 8 |
| 13 | s015 −1 | n045 → n037 → n036 → n028 → n020 | 54.6 | 64.6 | 10.1 | 3.28 | 7 |
| 14 | s010 +2 | n020 → n012 | 64.6 | 67.1 | 2.5 | 0.79 | 9 |
| 15 | s004 −9 | n012 → n004 → n005 | 67.1 | 71.6 | 4.5 | 1.52 | 0 |

Route sheet **v3**:

| # | To | Road path (nodes) | Departs, min | Arrives, min | Drive, min | km | Load after |
|---|---|---|---|---|---|---|---|
| 1 | s040 +5 | n058 → n050 → n051 → n052 | 0.0 | 6.9 | 6.9 | 2.54 | 5 |
| 2 | s033 +2 | n052 → n044 | 6.9 | 9.2 | 2.3 | 0.75 | 7 |
| 3 | s026 −4 | n044 → n036 | 9.2 | 11.5 | 2.2 | 0.76 | 3 |
| 4 | s021 −3 | n036 → n028 | 11.5 | 14.4 | 2.9 | 0.83 | 0 |
| 5 | s014 +3 | n028 → n027 → n019 | 14.4 | 20.0 | 5.6 | 1.84 | 3 |
| 6 | s012 +4 | n019 → n018 → n017 → n016 | 20.0 | 27.4 | 7.4 | 2.51 | 7 |
| 7 | s000 −4 | n016 → n008 → n000 | 27.4 | 32.7 | 5.3 | 1.80 | 3 |
| 8 | s001 −1 | n000 → n001 | 32.7 | 35.0 | 2.3 | 0.79 | 2 |
| 9 | s006 −2 | n001 → n002 → n003 → n004 → n005 → n006 → n007 | 35.0 | 50.1 | 15.1 | 4.94 | 0 |
