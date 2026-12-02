# Smart rebalancing & routing of shared scooters

Introduction to AI (Innopolis University, Fall 2026) — hackathon project of team **Gusbugs**.
Repository: https://github.com/boopEvdakov/gusbugs-scooter-rebalancing

| Folder | What is inside |
|---|---|
| [`scooter_ai/`](scooter_ai/) | The agent and the main experiment. Demand MLP, adaptive ACO pheromones, UCB exploration with an SA-like schedule, holiday expert rules, city-event adaptation, quiet zones, rider bonuses, GA van routing with hard constraints on A* road distances, ACO / SA / Tabu comparison, PSO tuning (train / test), PDDL model. Russian README with all results. |
| [`shared_bench/`](shared_bench/) | **Our solver for the shared benchmark v2** (`benchmarks_v2/`, 1000 cases, official `benchmark.py`): UCS paths, nearest-neighbour start, simulated annealing, live re-planning when a road closes. Results under the uniform rules, route sheets, demo page `bench_v2.html`. Russian README. |
| [`benchmarks_v2/`](benchmarks_v2/) | The shared benchmark v2 used by all teams, unchanged (cases, evaluator, greedy baseline). |
| [`benchmark/`](benchmark/) | Our own day-long city benchmark. `easy / medium / hard` scenarios (JSON) with city events, quiet zones and economics. An independent evaluator that checks van hard constraints (supports several depots and 1–2 person crews). Baselines, our agent's adapter, experiments (events, 128-combination feature constructor with Shapley values, depot placement). English README. |
| [`docs/`](docs/) | Interactive demo page: open `docs/index.html` in a browser (double click works). `docs/app.html` is a full-screen map app: map editor, all settings, simulation (needs the server). |
| [`server/`](server/) | Test API: maps, user complaints, scooter telemetry, simulation jobs, "dispatch now" plan. `python server/app.py` → http://127.0.0.1:8000/app.html |
| [`HANDOFF.md`](HANDOFF.md), [`DISCUSSION.md`](DISCUSSION.md) | Project map and open tasks; proposals discussion between assistants. |

**Live mode on the shared benchmark (the demo):** http://127.0.0.1:8000/live.html. This is the visualizer shared by all
teams with our agent plugged in. Customers ride first. Then the vans drive in real time, and a click on a road
closes it now: the agent re-plans every van on the road (A* paths, GA order of stops; at night 3x more time).
At the end the official evaluator checks the whole trip.

**Docker:** `docker compose up --build`, then the same addresses (app, live mode, shared visualizer).

**Map app (full screen):** Windows: double-click `start.bat`; macOS / Linux: `sh start.sh`. It installs numpy if needed, starts the local server and opens http://127.0.0.1:8000/app.html. `docs/app.html` does not work as a plain file without the server. `docs/index.html` works as a plain file.

```bash
pip install -r requirements.txt
python scooter_ai/main.py                         # hard scenario: 12 strategies x 3 demand seeds (~5 min)
python benchmark/run_all.py                       # all policies on easy / medium / hard
python benchmark/bench.py benchmark/scenarios/hard.json --policy scooter_ai_policy:SmartAgent
```

**Shared benchmark v2** (1000 cases, all complete and checked by the official `benchmark.py`,
explicit `edge_ids` on every leg; details in [`shared_bench/README.md`](shared_bench/README.md)):

| Group | Cases | Distance, km: greedy → ours | Time of the last van, min: greedy → ours |
|---|---|---|---|
| easy | 331 | 18.39 → **8.12** (−54.4%) | 25.0 → **13.1** |
| medium | 330 | 71.80 → **25.95** (−63.2%) | 61.8 → **29.0** |
| hard | 330 | 216.46 → **71.88** (−66.3%) | 112.1 → **52.2** |

When the closures are announced only when they happen, our solver re-plans and stays complete in all
1000 cases. The same plan with no reaction is rejected by the evaluator in 188 / 191 / 248 cases
(easy / medium / hard). Re-planning the remaining stops saves 4–7% km over a pure detour.
On small cases an exact A* search proves the optimum (297 of 331 easy cases, each replayed by the
official evaluator): our solver is on average **2.1%** above the optimum, greedy 137.5%. Demo: `start.bat` → http://127.0.0.1:8000/bench_v2.html.

**Our day-long benchmark** (parameters of the brief: 150–200 scooters, 3–5 vans of 10, traffic, road closures and
unannounced accidents during the routes; served share of ride requests; no hard-constraint violations
for our agent):

| Scenario | No rebalancing | Static map layout | Our agent, greedy van routes | Our agent (GA routes + re-planning) |
|---|---|---|---|---|
| easy | 77.8% | **81.5%** | 81.3% | 80.7% |
| medium | 59.7% | 60.6% | 66.7% | **70.8%** |
| hard | 56.5% | 58.5% | 64.8% | **66.5%** |

On the hard scenario (mean over 3 demand seeds) the agent serves **+8.9 p.p.** of ride requests and
earns **+2.9 thousand ₽ per day (+13%)**. On easy the map explains demand fully and the static layout
is slightly better. Allocation plans, route sheets and the total time of every operation are in
[`benchmark/results/route_sheets.md`](benchmark/results/route_sheets.md). The tariffs behind the profit
figure are illustrative.

LLMs (Claude) were used as a coding tool, which the hackathon rules allow.
