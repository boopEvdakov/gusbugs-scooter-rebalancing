# Prompt for the deck (copy everything below the line)

Attach: the current deck `Scooter_rebalancing.pptx`, the reference images for the style, the script
`presentation/SPEECH_EN_RU.md`, and the images `presentation/live_demo_riders.png`,
`presentation/live_demo_replan.png`, `presentation/shared_visualizer_our_solution.png`,
`presentation/qr_repo.png`, `presentation/qr_readme_ru.png`.

---

Rebuild the attached deck **Scooter_rebalancing** in the **new order of speakers** below. Keep its visual style.
16:9, one idea per slide, big numbers, at most ~25 words of body text per slide, footer "Gusbugs" + slide number.
**Use every number exactly as given; do not invent or round differently.** Put the speaker's text for each slide
from the attached `SPEECH_EN_RU.md` (English part) into the slide's speaker notes. Total time 9:20.

Changes from the previous version, apply everywhere:
- **Team name: Gusbugs.**
- **Source code: https://github.com/boopEvdakov/gusbugs-scooter-rebalancing** (GitHub). It is a new repository;
  the old link must not appear anywhere.
- **Van routes are planned by simulated annealing**, not by the genetic algorithm. GA is mentioned only as a
  method we compared. **Remove PDDL** wherever it appears.
- Credit Всеmogущие for the shared benchmark and team SOS for the shared visualizer.

## 1 · Title — Bogdan Poliakh (0:15)
SMART REBALANCING AND ROUTING OF SHARED SCOOTERS · Team Gusbugs · Bogdan Poliakh, Rustam Gaynutdinov, Aleksandr Voronin, Lilia Shagidullina, Stanislav Saraev ·
Introduction to AI, Fall 2026, Innopolis University · Source code (GitHub): the link above.

## 2 · The problem — Bogdan Poliakh (0:35)
Title "Scooters end up where nobody needs them". Morning: homes → metro, offices · Daytime: centre, malls, parks ·
Evening: homes, bars. "2–5 empty vans × 10 scooters". Goal: "Balance stock • minimise km • report the last van •
re-plan when a road closes".

## 3 · Van routing on a road graph — Lilia Shagidullina (0:40)
Title "Routes on a road graph: A* + simulated annealing". Left: "Shared benchmark of all teams: 1000 cities,
stations with surplus or deficit, vans of 10". Middle: path between stations = **A\*** (straight-line heuristic,
always the shortest path). Right: order of stops = **nearest neighbour → simulated annealing**. Small bar pair
"Same computing time, hard cities, km (lower is better)": annealing **79.2** vs GA **91.7**.

## 4 · A road closes during the trip — LIVE DEMO 1 — Lilia Shagidullina (1:10)
Title "Road closed? The plan is rebuilt on the fly". Subtitle "Hard group · 330 cases · closures announced only
when they happen". Three columns: **No reaction: 248 of 330 plans rejected** · **Detour only: 72.6 km, all
complete** · **Re-plan the remaining stops: 67.7 km, all complete**. Line: "Live: click a road → every van on the
road is re-planned in 1.5 s (A* + simulated annealing; at night 3× more time)". Label **LIVE DEMO · real time**.

## 5 · Shared benchmark results — Lilia Shagidullina (0:35)
Title "On the shared benchmark we drive 54–66% less than the baseline". Subtitle "1000 cases · official evaluator ·
explicit road paths". Grouped bars, distance km, greedy vs ours: easy (331) 18.39 vs **8.12** (−54%), medium (330)
71.80 vs **25.95** (−63%), hard (330) 216.46 vs **71.88** (−66%). Small chart, last van (min): 25.0 vs **13.1**,
61.8 vs **29.0**, 112.1 vs **52.2**. Footer: "1000 of 1000 complete · better on both metrics in 985 of 991 ordinary
cases · small cases (297 proven optima): **2.1%** above the optimum, greedy 137.5%".

## 6 · "But we did not stop there": a living city — Rustam Gaynutdinov (0:45)
Title "Our own city behaves like a real one". Six tiles: Place × hour demand · Hidden local demand · Rush-hour
offices, metro, bridges (up to 2× slower) · Repairs, construction, concerts · Accidents during the trip · Complaints.
Bottom line: "The agent never sees the hidden demand or future accidents; it learns only from rides".

## 7 · Planning in a living city — Rustam Gaynutdinov (0:50)
Title "More rules for the planner". Four icons:
- Quiet zones: schools 0 scooters during lessons, hospital ≤ 2;
- Construction: no parking in fenced blocks;
- Announced closure: detour from the start;
- Accident mid-trip: van stops at its block, the rest is re-planned.

Small table "Five optimisers inside the whole city (hard, 3 demand seeds, all 4 weeks), rides served": simulated
annealing **68.3%** · Tabu **66.8%** · GA **66.6%**. Strip at the bottom "Still missing: weather & seasons · demand
we never see · real tariffs".

## 8 · Where demand is: neural network + exploration — Aleksandr Voronin (0:40)
Title "A small neural network finds high- and low-demand zones". Bars on unseen days: correlation MLP **0.80** vs
perceptron **0.62**; R² MLP **0.37** vs perceptron **0.06**. Right card "UCB1: send a few scooters to blocks we
rarely observe".

## 9 · ACO pheromones + what each feature is worth — Aleksandr Voronin (0:35)
Title "Rides leave pheromone trails". Small flow: Rides → Corridors → Evaporation → Targets. Shapley bars (served
share, p.p.):
- Exploration (UCB) **+6.36**
- ACO pheromones **+2.13**
- Annealing routes **+1.69**
- Neural network **+1.48**
- City events **+1.21**
- Rider bonuses **+0.11**
- Quiet zones **+0.06**

Big figure "72.2% / 59.2% — all features on / all off".

## 10 · Our benchmarks + LIVE DEMO 2 — Aleksandr Voronin (0:50)
Title "In our city the agent serves up to 11 points more". Table, rides served (our 3 city benchmarks), columns
"No rebalancing / Static layout / Our agent":
- easy 77.8% / **81.5%** / 81.2%;
- medium 59.7% / 60.6% / **71.1%**;
- hard 56.5% / 58.5% / **67.6%**.

"0 violations". Small line "PSO (side experiment): +1 p.p. rides, same profit → defaults kept". Label **LIVE DEMO 2 ·
city map**.

## 11 · Tools for the operator — Stanislav Saraev (0:45)
Title "Beyond routes: depots, alerts, fleet size". Three cards:
- **Depots** (p-median, simulated annealing, checked by brute force): 3 depots → **−40% van km, +1.6k ₽/day**.
- **Shortage alert** example: "Day 16, morning: district A3 ran out of scooters in 86% of hours, ≈6 riders
  missed".
- **How many scooters to buy** (hard, 3 seeds), table 150 → 225 scooters:
  - 1 corner depot: served 66.9% → 76.2%, profit 24,885 → 24,844 ₽/day (vans eat the gain);
  - 3 depots: served 65.6% → 76.7%, profit 25,738 → **28,142 ₽/day**, ≈ **+32 ₽ per added scooter per day**.

  Footnote "Payback in days = price of a scooter ÷ 32. Tariffs illustrative".

## 12 · Scaling, API and future work — Stanislav Saraev (0:40)
Title "From prototype to product". Big numbers (full-day city, hard, 3 seeds): **+11.0 p.p.** rides served (55.9% →
66.9%) · **+3.2k ₽/day** (+15%) · **0** violations. API now: maps · complaints · telemetry · van plans · live
re-planning. API next: authentication · webhooks · GBFS feed import · tasks to drivers' app · bonus offers to the
rider app. Future work: exact optima and lower bounds for large cities · demand we never see. Pilot: 2 weeks shadow
→ A/B on half the districts → launch.

## 13 · Pros & Cons — Stanislav Saraev (0:30)
- PROS:
  - 1000 of 1000 complete;
  - real-time re-planning;
  - 2.1% from the optimum on small cases;
  - one method in both simulations: A* + annealing.
- CONS:
  - hard runs differ by ±10 km;
  - optimum known only for small cases;
  - easy city: static 81.5% vs agent 81.2%;
  - slower recovery after events on medium (62.5% vs 65.3%).

## 14 · Team, code, QR codes — Bogdan Poliakh (0:30)
Title "Who did what". Table "Speaking part" per member:
- Bogdan Poliakh — intro, problem, code & partners;
- Lilia Shagidullina — routing, real time, shared benchmark, demo;
- Rustam Gaynutdinov — living city, planning rules;
- Aleksandr Voronin — demand network, ACO, exploration, PSO, our benchmarks, demo;
- Stanislav Saraev — operator tools, API, scaling, pros & cons.

Column "What each member built":
- Bogdan Poliakh — presentation, demo recording, architecture & code, visualization;
- Lilia Shagidullina — search methods for the shared benchmark, route re-planning;
- Rustam Gaynutdinov — idea of the live map and a more realistic city, ideas to improve the algorithms, presentation review;
- Aleksandr Voronin — demand network (MLP vs perceptron), ACO pheromones, UCB exploration, PSO tuning, Shapley feature
  analysis, our city benchmarks and runs, testing, result checks;
- Stanislav Saraev — business value, operator features, team organisation, solution ideas, API, scaling.
 Two QR codes from the attached images: "Code
(GitHub)" and "Инструкция на русском". Lines:
- "Docs in English and Russian — for Russian partners";
- "Runs with one command: docker compose up";
- "Shared benchmark v2 by Всеmogущие · shared visualizer by SOS";
- "LLM coding assistants used as permitted".

## 15 · Backup (not timed)
Title "Live demo backup". Main image `live_demo_replan.png`, smaller `live_demo_riders.png`. Caption
"medium_daytime_s110: without reaction rejected · re-planning 23.2 km · greedy 61.2 km".
