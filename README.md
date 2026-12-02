# Gusbugs — smart rebalancing and routing of shared scooters

**English** · [Русский](README.ru.md) · [How it works, in simple words (Russian)](HOW_IT_WORKS.ru.md)

Hackathon project of team **Gusbugs** (Bogdan Poliakh, Rustam Gaynutdinov, Aleksandr Voronin, Liliia Shagidulinna, Stanislav Saraev) for *Introduction to AI*,
Innopolis University, Fall 2026.
Repository: <https://github.com/boopEvdakov/gusbugs-scooter-rebalancing>

An operator of shared e-scooters moves scooters with vans (capacity 10, empty at the start) so that
every part of the city has scooters for the next time slot: morning, daytime, evening, night. The city
is a road graph whose travel times change with traffic, and roads get blocked while the vans drive.
Our system:
- predicts where demand will be;
- decides how many scooters each zone needs;
- routes the vans;
- re-plans the routes in real time when a road closes.

---

## 1. Quick start

| How | Command |
|---|---|
| Windows | double-click `start.bat` |
| macOS / Linux | `sh start.sh` |
| Docker | `docker compose up --build` |
| By hand | `pip install -r requirements.txt` and `python server/app.py` |

All four start the same local server on port 8000 and open these pages:

| Page | Address | What it is |
|---|---|---|
| **City map** | http://127.0.0.1:8000/app.html | Simulation 1 (below): map editor, every setting, full-day simulation, results, **live van trip** with road blocks. The **EN / RU** button in the top bar switches the language |
| **Live shared benchmark** | http://127.0.0.1:8000/live.html | Simulation 2 (below): the visualizer of all teams with our agent plugged in; vans drive in real time, a click blocks a road |
| Shared visualizer | http://127.0.0.1:8000/vizualizator.html | The visualizer of all teams, unchanged: load any case, any team's solution and a reroute log |
| Shared benchmark replay | http://127.0.0.1:8000/bench_v2.html | Solve a case and compare greedy, ours, re-plan, detour-only and no-reaction side by side |
| Story page | `docs/index.html` (also works as a plain file) | A day of the city explained step by step, without the server |

The server needs Python 3.9+ and numpy. matplotlib is only needed for the offline plots.

---

## 2. Two simulations: which is which

The project has **two simulations**. They answer different questions and use different maps.

| | **1. City simulation** (our world) | **2. Shared benchmark v2** (all teams) |
|---|---|---|
| Question | Over days and weeks, does the agent serve more rides and earn more? | For one trip, which van visits which station, in what order and by which roads, with the least driving? |
| Map | A 12 × 12 grid of 500 m city blocks with a river and bridges (section 3.1) | A road graph from a JSON file: 8, 24 or 64 nodes (section 3.2) |
| What happens | Customers request rides every minute. Scooters move and drain their batteries. The agent learns every night. Vans work before each time slot. City events, quiet zones, bonuses and complaints all play a part | Stations have a surplus or a deficit. The vans must fix all of it before the deadline |
| Main metric | Share of ride requests served, profit, no hard-constraint violations | Metric 2: total distance; metric 1: time of the last van; the solution must be complete |
| Evaluator | `benchmark/bench.py` (ours) | `benchmarks_v2/benchmark.py` (official, shared) |
| Road paths | Uniform-Cost Search gives all zone-to-zone travel times at once (the planner needs every pair). A\* draws the actual path on the map and in the route sheets. Both give the same shortest paths | A\* with a straight-line heuristic for every leg (checked: identical to UCS) |
| Order of stops | Simulated annealing (in the full simulation it served the most rides; GA+PMX, Ant System and Tabu were compared) | Simulated annealing (best on hard; GA selectable in live mode) |
| Road closed during the trip | Vans on the road stop at the block they are in. The rest is re-planned: exact search for ≤ 6 stops, annealing otherwise | A van on an edge drives to the next node. The rest is re-planned by annealing (or GA) within a time limit |
| More thinking time at night | live mode: annealing gets 3× more iterations | live mode: 4.5 s instead of 1.5 s per re-plan |
| Live mode | `app.html` → panel "🔴 Live trip" ("🔴 Живой рейс" in Russian) | `live.html` |
| Code | `scooter_ai/` (agent), `benchmark/` (evaluator, scenarios, experiments) | `shared_bench/` (our solver), `benchmarks_v2/` (shared set) |

Why UCS in simulation 1 and A\* in simulation 2:
- Simulation 1 needs the distances between all pairs of 132 blocks many times per plan. One UCS from a
  block reaches all the others in one pass, whereas A\* answers one origin–destination pair at a time.
- Simulation 2 asks for paths pair by pair, so A\* fits better.

Both are optimal and find the same paths.

---

## 3. The maps

### 3.1 City maps (simulation 1)

- **Grid.** 12 × 12 blocks of 500 m; a river runs through the city with 3 bridges. Vans drive between
  neighbouring blocks (8 directions, no corner cutting through water). A drive takes longer in the
  rush hours (07–10, 17–20) and in offices, metro blocks and on bridges.
- **Block types:**
  - housing;
  - metro / transport;
  - offices;
  - malls;
  - parks;
  - bars.

  They set the demand by hour: in the morning people go from housing to metro and offices, in the evening back.
- **Objects:**
  - van depots;
  - quiet zones: schools, a hospital, a tourist square, a theatre, with scooter limits by hour;
  - city events: bridge repair, construction, a concert;
  - 💥 accidents during a van trip, which the agent is not told about in advance.
- **Templates `easy` / `medium` / `hard`.** These are the three scenarios of our benchmark
  (`benchmark/scenarios/*.json`):

  | | easy | medium | hard |
  |---|---|---|---|
  | days | 7 | 14 | 28 (with holidays) |
  | scooters | 200 | 180 | 150 |
  | vans × capacity | 5 × 10 | 4 × 10 | 3 × 10 |
  | demand fully explained by the map | yes | no: hidden local demand | no |
  | new hotspots | – | 1 | 3 |
  | announced city events | – | 3 | 4 |
  | unannounced accidents | 2 | 4 | 6 |

- **Your own maps.** Draw a map in `app.html` (brushes for every block type and object). You can save it
  to the server (`server/data/maps/`), or export and import it as JSON.

### 3.2 Shared benchmark graphs (simulation 2)

- 1000 cases in `benchmarks_v2/cases/`, the same for all teams (format: `shared/VIZUALIZATOR_GUIDE.md`; rules for
  comparison: `shared/uniform_rules_for_everyone.txt`). Every case is checked against the SHA-256 in
  `manifest.json` before a run.

  | Group | Cases | Nodes | Vans of 10 | Road closures |
  |---|---|---|---|---|
  | easy | 331 | 8 | 2 | 1 |
  | medium | 330 | 24 | 3 | 1 |
  | hard | 330 | 64 | 5 | 2 |
  | control (`edge_*`) | 9 | 5 | 2 | 0–1 |

- **Edges.** Each edge has its km and a travel time for each period (morning, daytime, evening, night).
  The period sets the deadline.

---

## 4. How the agent works (simulation 1)

Every night the agent learns from the day's rides. Before each time slot it plans the vans.

| Step | Algorithm (course week) | File |
|---|---|---|
| Expected demand per zone and hour | **MLP** neural network with backprop; a perceptron as the baseline (13) | `scooter_ai/demand_nn.py` |
| Where scooters will go | **ACO pheromones**: rides leave trails on corridors, which evaporate every night (11) | `scooter_ai/planner.py` |
| Where we know too little | **UCB1** sends a few scooters to rarely observed zones (7) | `scooter_ai/planner.py` |
| Holidays | **Expert rules**, IF–THEN (4) | `scooter_ai/planner.py` |
| Target number of scooters per zone | fitness = minutes of riding; idle scooters move "a little" (9) | `scooter_ai/planner.py` |
| Road graph with traffic | **UCS** for all travel times, **A\*** for the drawn paths (5–6) | `benchmark/bench.py` (`Roads`) |
| Order of stops and quantities | **Simulated annealing** with hard constraints: capacity, shift, quiet zones (6); compared with GA + PMX (9–10), Ant System (11) and Tabu (6) | `scooter_ai/routing.py` |
| Re-planning after an accident | exact search (≤ 6 stops) or annealing from where each van is | `scooter_ai/routing.py`, `benchmark/scooter_ai_policy.py` |
| Depot placement | p-median by **simulated annealing**, checked by brute force (6) | `benchmark/run_fleet.py` |
| What each feature is worth | Shapley values over all 128 on/off combinations | `benchmark/run_features.py` |

One more course algorithm was tried as a **side experiment and is not part of the running agent**:
- **PSO (11)**, `scooter_ai/pso_tune.py`, tuned 4 numbers of the agent: the scooters kept per expected ride,
  the weight of the pheromones against the neural network, the pre-holiday boost at malls, and the share of
  the fleet kept exploring. It was tuned on one demand seed and tested on three others: +1.0 p.p. served, but
  the same profit (−58 ₽ a day) and +5.4 km a day, so the defaults were kept.

The agent never sees the hidden truth of the scenario, future accidents or future complaints. It learns
from observed rides only (demand is censored: lost customers are not visible).

## 5. How our planner works (simulation 2)

| Step | Algorithm | File |
|---|---|---|
| Road path between two stations | **A\***, straight-line heuristic (admissible: no road is shorter than the straight line). The path respects the time each road closes | `shared_bench/solver_v2.py` (`Network`) |
| First plan | **Nearest neighbour**: the earliest free van goes to the closest station where it is useful | `Problem.nearest_neighbour` |
| Better plan | **Simulated annealing** over the stop lists of all vans: relocate, segment move, swap, 2-opt, add / remove a visit, exchange tails | `Problem.anneal` |
| Alternative | **Genetic algorithm**: tournament selection, van-wise crossover with repair, the same moves as mutation, elitism | `Problem.genetic` |
| Road closes during the trip | The solver is not told in advance. At the closure every van on the road reports where it is, and the rest is planned again | `DynamicRun` |
| Distance to the optimum | **A\*** over (van, node, scooters left per station, time); proves the optimum on small cases | `shared_bench/exact_v2.py` |

The decoder turns a list of stations per van into quantities. Pick-ups are capped by what the van can
still deliver, so the capacity of 10 is never broken.

---

## 6. Showing the live modes

**City (simulation 1).**
1. Open `app.html`, press **EN** in the top bar for English, choose a template (for example `easy`) and open the panel "🔴 Live trip".
2. Choose a day and an operation (05:00, 08:00, 15:00, 20:00) and press "▶ Начать живой рейс". The full
   simulation with every feature runs to that moment (1–2 s) and freezes.
3. The vans leave. 1x is real time.
4. Click a block, or press "💥 Случайное ДТП". The vans on the road stop at the block they are in. The
   agent re-plans the rest in about 0.1–0.3 s, and the new A\* paths avoid the block. Driven paths are
   solid, the plan ahead is dashed, and each van shows its load. Accidents drawn with the 💥 brush for
   this day and hour are announced at their minute. Until then they are shown as ⏳ with their time: the agent
   does not know them yet, so its routes may still cross them. At that minute the routes are rebuilt around the
   block, which turns into a red 💥. Accidents of other days are hidden in the live trip.

**Shared benchmark (simulation 2).**
1. Open `live.html`, choose a case (for example `medium_daytime_s110`) and press "🔴 Live: our agent".
2. Customers ride first (accelerated, ~14 s). Their trips create the imbalance of the case.
3. The vans drive in real time. A click on a road, "💥 Random accident", or a closure of the case
   re-plans every van on the road. The planner badge shows the iterations (or GA generations) and the seconds.
4. At the end the official `benchmark.py` checks the whole trip. The solution, the reroute log and the
   case with the closures can be downloaded and opened in the original `vizualizator.html`.

---

## 7. Results

### Shared benchmark v2

All 1000 solutions are complete and checked by the official evaluator, with explicit road paths on
every leg. Details: [`shared_bench/README.md`](shared_bench/README.md).

| Group | Distance, km: greedy → ours | Time of the last van, min: greedy → ours |
|---|---|---|
| easy (331) | 18.39 → **8.12** (−54%) | 25.0 → **13.1** |
| medium (330) | 71.80 → **25.95** (−63%) | 61.8 → **29.0** |
| hard (330) | 216.46 → **71.88** (−66%) | 112.1 → **52.2** |

- **Optimum on small cases.** It is proven for 297 of 331 easy cases. Our solver is on average **2.1%**
  above it, greedy 137.5%.
- **Closures announced only when they happen:**
  - with re-planning, all 1000 solutions stay complete;
  - with no reaction, the evaluator rejects 188 / 191 / 248 plans (easy / medium / hard);
  - re-planning the remaining stops saves 4–7% km compared with a detour only.

### City simulation

| Scenario | No rebalancing | Static map layout | Our agent |
|---|---|---|---|
| easy | 77.8% | **81.5%** | 81.2% |
| medium | 59.7% | 60.6% | **71.1%** |
| hard | 56.5% | 58.5% | **67.6%** |

The table gives the served share of ride requests. Our agent had 0 violations in every scenario.
- **Hard** (mean of 3 demand seeds): +11.0 p.p. of rides served (55.9% → 66.9%) and +3.2 thousand ₽ per day (+15%).
- **Easy:** the map explains demand fully, and the static layout is slightly better.
- **Depots:** 3 optimally placed depots give −40% van km and +1.6 thousand ₽ per day.
- **Why annealing routes:** in the full simulation the agent with annealing serves more rides than with
  GA (+1.2–1.7 p.p.) or Tabu search (+0.4–1.4 p.p.) over 3 demand seeds, with 0 violations.
- **How many scooters to buy** (`benchmark/run_fleet_size.py`): going from 150 to 225 scooters serves ~10 p.p.
  more rides. With one corner depot the vans eat the gain (profit flat); with 3 depots near the centre profit
  grows by 2.4 thousand ₽ a day, about 32 ₽ per added scooter per day.

The tariffs are illustrative. Route sheets with paths and times are in
[`benchmark/results/route_sheets.md`](benchmark/results/route_sheets.md) and
[`shared_bench/results/route_sheets_v2.md`](shared_bench/results/route_sheets_v2.md).

---

## 8. Reproducing

```bash
pip install -r requirements.txt

# simulation 1: our city benchmark and experiments
python benchmark/run_all.py                 # all policies on easy / medium / hard -> benchmark/results/results.md
python benchmark/route_sheets.py            # allocation plans, route sheets, total time
python scooter_ai/main.py                   # hard scenario, 12 strategies x 3 demand seeds
python benchmark/run_features.py            # 128 feature combinations + Shapley values
python benchmark/run_fleet.py               # depot placement, crew, capacity

# simulation 2: shared benchmark v2
python shared_bench/run_v2.py               # all 1000 cases under the uniform rules (~25 min on 19 processes)
python shared_bench/exact_v2.py             # exact optimum on small cases
python shared_bench/route_sheets_v2.py      # route sheets for chosen cases
python shared_bench/export_for_visualizer.py medium_daytime_s110   # files for vizualizator.html

# tests
python server/test_api.py                   # API (the server must be running)
python -m unittest shared_bench/test_solver_v2.py
```

## 9. Repository layout

```
benchmark/          simulation 1: evaluator (bench.py), scenarios easy/medium/hard, our agent's adapter,
                    experiments (events, features + Shapley, fleet), results
scooter_ai/         the agent: city model, demand MLP, planner (ACO, UCB, rules), van routing (SA, GA, ACO,
                    Tabu), PSO tuning; Russian README with all experiments
benchmarks_v2/      simulation 2: the shared benchmark of all teams, unchanged (cases, official evaluator)
shared/             files of another team, unchanged: shared visualizer, its guide, uniform rules
shared_bench/       our solver for the shared benchmark, runs under the uniform rules, exact optimum,
                    route sheets, live-page builder, tests; Russian README
server/             local server and test API (maps, complaints, telemetry, simulations, live modes)
docs/               web pages: app.html (city), live.html + live_agent.js (shared benchmark live),
                    city_live.js (city live trip), i18n.js (EN/RU switch of app.html), vizualizator.html (copy of shared/), bench_v2.html,
                    index.html (story page)
presentation/       slides, speaker script, screenshots
notes/              working notes (Russian): project map and journal (HANDOFF), proposals discussion,
                    defense notes, prompts for the slides
README.ru.md        this README in Russian
HOW_IT_WORKS.ru.md  how everything works, in simple words, with the terms (Russian)
start.bat, start.sh, Dockerfile, docker-compose.yml, requirements.txt
```

## 10. API (short)

The full list is at http://127.0.0.1:8000/api.

| Area | Endpoints |
|---|---|
| Maps | `GET/POST /api/maps`, `GET/PUT/DELETE /api/maps/{id}` |
| City simulation | `POST /api/simulate`, `POST /api/depots/optimize` → `GET /api/jobs/{id}` |
| City data | `POST /api/feedback` (complaints), `POST /api/telemetry`, `GET /api/stats`, `POST /api/plan` |
| City live trip | `POST /api/city/live/start`, `POST /api/city/live/{id}/block` |
| Shared benchmark | `GET /api/v2/cases`, `POST /api/v2/solve` |
| Shared benchmark live | `POST /api/live/start`, `POST /api/live/{id}/close`, `POST /api/live/{id}/finish` |

## 11. Credits

- The shared benchmark v2 (`benchmarks_v2/`, `shared/uniform_rules_for_everyone.txt`) was made by team
  Всеmogущие, and the shared visualizer (`shared/vizualizator.html`, `shared/VIZUALIZATOR_GUIDE.md`) by team SOS,
  for all teams. We use them unchanged. `docs/live.html` is built from the visualizer by `shared_bench/make_live_page.py`
  and only adds the live mode.
- LLM coding assistants were used as a coding tool, which the hackathon rules allow.
- Course materials (lecture slides) are not part of this repository.
