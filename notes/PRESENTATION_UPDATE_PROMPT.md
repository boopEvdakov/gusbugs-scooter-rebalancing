# Update prompt for the deck (copy everything below the line, attach the deck and the screenshots)

This replaces the earlier update prompt: it contains all changes at once.

---

Update the attached deck **Scooter_rebalancing**. Keep the style and the layout. Timing: 9:30 in total
(Bogdan 2:25, Rustam 1:20, Sasha 1:35, Liliia 2:00, Stas 2:10); slide 13 now takes 0:30, slide 14 0:20, slide 12
0:30. The full speaker script in English and Russian is attached as `SPEECH_EN_RU.md`: use its text for the
speaker notes of each slide. **Use the numbers below exactly. Do not invent numbers.** Where this prompt gives a
new number, it replaces the old one on the slide and in the script. Keep the remaining `[TODO …]`
placeholder visible.

The main change: **our van routes are now planned by simulated annealing (SA), not by the genetic algorithm.**
We tested both in the full city simulation, and annealing served more rides. GA is still mentioned, but only
as a method we compared. Remove PDDL if it appears anywhere.

Attached screenshots:
- `live_demo_riders.png` — customers ride, vans wait;
- `live_demo_replan.png` — vans drive in real time after a road was blocked and re-planned;
- `shared_visualizer_our_solution.png` — our solution in the visualizer shared by all teams.

## All slides
- Team name: **Gusbugs** (title, footer of every slide, script).
- Source code: **https://github.com/boopEvdakov/gusbugs-scooter-rebalancing**, label "Source code (GitHub)".
  This is a **new repository**: the old link must not appear anywhere. It is private until the deadline and
  public after it.
- The placeholder "Shared benchmark v2 and shared visualizer by [TODO team name]" stays: it is the other team.

## Slide 3 — Our agent
- ROUTE box: "A* paths · simulated annealing".
- Script: "Road paths come from A*. The order of stops comes from simulated annealing. We tried five
  optimisers, and in the full city simulation annealing served the most rides."

## Slide 6 — Neural network + exploration
- Bars on unseen days: MLP correlation **0.80**, R² **0.37**; single-layer perceptron correlation **0.62**,
  R² **0.06**.
- Script: "On unseen days the network reached a correlation of 0.80 with simulated demand, compared with 0.62
  for a single-layer perceptron."

## Slide 7 — ACO pheromones + Shapley
- Shapley chart (served share, p.p.), in this order:
  - Exploration (UCB) **+6.36**
  - ACO pheromones **+2.13**
  - Annealing routes **+1.69** (replaces "GA routes")
  - Neural network **+1.48**
  - City events **+1.21**
  - Rider bonuses **+0.11**
  - Quiet zones **+0.06**
- Takeaway: "All features on: **72.2%** of rides served; all off: **59.2%**."
- Script: replace the numbers accordingly. Rider bonuses now have a small positive contribution (+0.11).

## Slide 8 — Van routing (Liliia)
- Title: "Five optimisers compared; annealing wins in the full city"
- Bar chart "Rebalancing before a time slot, cost (lower is better)":
  - Greedy **98.9**
  - Ant System **69.0**
  - GA (PMX) **48.5**
  - Simulated annealing **47.8**
  - Tabu Search **46.6**
- Small table under the chart, "In the full city simulation (hard, 3 demand seeds, all 4 weeks), rides served":
  - simulated annealing **68.3%**;
  - Tabu **66.8%**;
  - GA **66.6%**.
- Script: "On a single task annealing, Tabu and GA are within a few percent of each other. So we chose by the
  full simulation: with annealing the agent served the most rides, 68.3% against 66.6% with GA and 66.8% with
  Tabu, with zero violations. That is why annealing plans our vans, and it re-plans them after an accident."

## Slide 9 — Road closed? (Liliia, live demo)
- Keep the three columns (248 rejected / 72.6 km / 67.7 km).
- Label: **LIVE DEMO · real time**.
- Line under the columns: "Live: click a road → every van on the road is re-planned in 1.5 s (A* + simulated
  annealing; at night 3× more time)."
- Stage directions, short and in italics:
  - *Before the talk: run `start.bat` (or `docker compose up`), open
    `http://127.0.0.1:8000/live.html?case=medium_daytime_s110`, press "🔴 Live: our agent". Customers ride for
    14 s, then the vans start. Press "Pause" right away.*
  - *On this slide: set the speed to 40x and press "Start". Click a road in front of a van (or press "💥 Random
    accident"). Point at the planner badge (iterations, 1.5 s) and the ⟳ marker. At the end point at the
    official check: "complete · metric 1 · metric 2".*
- Spoken text (about 25 s, after the three numbers): "This is the visualizer that all teams share, with our
  agent plugged in. Time runs like a real clock. When I block a road now, the vans already driving report where
  they are, and annealing re-plans the rest in one and a half seconds. At night it gets three times longer. At
  the end the official evaluator checks the whole trip."

## Slide 10 — Shared benchmark results
- Numbers unchanged (18.39 → 8.12, 71.80 → 25.95, 216.46 → 71.88 km; 25.0 → 13.1, 61.8 → 29.0,
  112.1 → 52.2 min).
- Footer line: "Small cases, proven optimum (297 of 331 easy): our solver is 2.1% above the optimum; greedy is
  137.5% above."
- Script: add "On small cases an exact A* search proves the optimum, and our solver is 2.1% above it on average."

## Slide 11 — Product value and scaling
- Three big numbers (full-day city simulation, hard, 3 demand seeds):
  - **+11.0 p.p.** rides served (**55.9% → 66.9%**);
  - **+3.2k ₽ / day** profit (**+15%**);
  - **0** constraint violations.
- Depots line: "3 optimally placed depots: **−40%** van km and **+1.6k ₽** per day (p-median, simulated
  annealing, checked by brute force)."
- Script: replace the numbers accordingly.

## Slide 12 — Pros & Cons
- PROS:
  - "1000 of 1000 complete";
  - "Live re-planning in real time";
  - "2.1% from the optimum on small cases";
  - "One method in both simulations: A* + annealing".
- CONS:
  - "Hard runs: ±10 km";
  - "Optimum known only for small cases";
  - "Easy city: static 81.5%, agent 81.2%";
  - "Slower recovery after events on medium (62.5% vs 65.3%)".
- Script: replace the GA sentence with: "After a city event ends, the agent on medium recovers more slowly than
  an agent that ignores the announcements: 62.5 against 65.3 percent over the next three days. On the easiest
  city a static layout is still slightly better, 81.5 against 81.2 percent."

## Slide 13 — Next steps
- "Exact optima for medium and hard cases · Lower bounds for large graphs" (instead of "Exact small-case
  solutions").
- New row: "Open API for integrations · today: maps, complaints, telemetry, van plans, live re-planning; next:
  authentication, webhooks, GBFS feed import, tasks to drivers' apps, bonus offers to the rider app".

## Slide 14 — Who did what
- Line: "Shared benchmark v2 and shared visualizer by [TODO team name]."
- Line: "Runs with one command: docker compose up. Instructions in English and Russian."
- Source code line: the new GitHub link above.

## Slide 15 — Live demo backup
- Main image: `live_demo_replan.png`; smaller second image: `live_demo_riders.png`.
- Caption: "Live: customers ride, then vans drive in real time; a closure re-plans every van on the road.
  medium_daytime_s110: without reaction rejected, re-planning 23.2 km, greedy 61.2 km."
