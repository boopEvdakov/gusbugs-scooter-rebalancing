# Smart rebalancing & routing of shared scooters

Introduction to AI (Innopolis University, Fall 2026) — hackathon project.

| Folder | What is inside |
|---|---|
| [`scooter_ai/`](scooter_ai/) | The agent and the full experiment: city simulator, demand MLP, adaptive ACO pheromones, UCB exploration with an SA-like schedule, holiday expert rules, shortage alerts, GA van routing with hard constraints on A* road distances, ACO / SA / Tabu comparison, PSO tuning, PDDL model. Russian README with results. |
| [`benchmark/`](benchmark/) | Shared benchmark for all teams: `easy / medium / hard` scenarios (JSON), an independent evaluator that checks van hard constraints, two baselines, our agent's adapter and reference results. English README. |
| [`docs/`](docs/) | Interactive demo page: open `docs/index.html` in a browser (double click works). |

```bash
pip install numpy matplotlib
python scooter_ai/main.py                         # 4 weeks x 8 strategies + figures (~10 min)
python benchmark/run_all.py                       # all policies on easy / medium / hard
python benchmark/bench.py benchmark/scenarios/hard.json --policy scooter_ai_policy:SmartAgent
```

**Benchmark (served share of ride requests, no constraint violations for any policy):**

| Scenario | No rebalancing | Static map layout | Our agent |
|---|---|---|---|
| easy | 76.0% | 84.7% | **87.2%** |
| medium | 61.5% | 65.0% | **76.2%** |
| hard | 57.0% | 52.3% | **71.9%** |

LLMs (Claude) were used as a coding tool, which the hackathon rules allow.
