# Smart rebalancing & routing of shared scooters

Introduction to AI (Innopolis University, Fall 2026) — hackathon project.

| Folder | What is inside |
|---|---|
| [`scooter_ai/`](scooter_ai/) | The agent and the main experiment. Demand MLP, adaptive ACO pheromones, UCB exploration with an SA-like schedule, holiday expert rules, city-event adaptation, quiet zones, rider bonuses, GA van routing with hard constraints on A* road distances, ACO / SA / Tabu comparison, PSO tuning (train / test), PDDL model. Russian README with all results. |
| [`benchmark/`](benchmark/) | Shared benchmark for all teams. `easy / medium / hard` scenarios (JSON) with city events, quiet zones and economics. An independent evaluator that checks van hard constraints (supports several depots and 1–2 person crews). Baselines, our agent's adapter, experiments (events, 128-combination feature constructor with Shapley values, depot placement). English README. |
| [`docs/`](docs/) | Interactive demo page: open `docs/index.html` in a browser (double click works). `docs/app.html` is a full-screen map app: map editor, all settings, simulation (needs the server). |
| [`server/`](server/) | Test API: maps, user complaints, scooter telemetry, simulation jobs, "dispatch now" plan. `python server/app.py` → http://127.0.0.1:8000/app.html |
| [`HANDOFF.md`](HANDOFF.md), [`DISCUSSION.md`](DISCUSSION.md) | Project map and open tasks; proposals discussion between assistants. |

**Map app (full screen):** Windows: double-click `start.bat`; macOS / Linux: `sh start.sh`. It installs numpy if needed, starts the local server and opens http://127.0.0.1:8000/app.html. `docs/app.html` does not work as a plain file without the server. `docs/index.html` works as a plain file.

```bash
pip install -r requirements.txt
python scooter_ai/main.py                         # hard scenario: 12 strategies x 3 demand seeds (~5 min)
python benchmark/run_all.py                       # all policies on easy / medium / hard
python benchmark/bench.py benchmark/scenarios/hard.json --policy scooter_ai_policy:SmartAgent
```

**Benchmark (served share of ride requests, no hard-constraint violations for any policy):**

| Scenario | No rebalancing | Static map layout | Our agent, greedy routes | Our agent (GA routes) |
|---|---|---|---|---|
| easy | 76.0% | 84.7% | 84.4% | **86.8%** |
| medium | 61.4% | 66.5% | 74.0% | **76.3%** |
| hard | 58.7% | 54.8% | 68.9% | **71.8%** |

On the hard scenario (mean over 3 demand seeds) the agent serves **+15 p.p.** of ride requests and
earns **+47 thousand ₽ per day**. The tariffs behind the profit figure are illustrative.

LLMs (Claude) were used as a coding tool, which the hackathon rules allow.
