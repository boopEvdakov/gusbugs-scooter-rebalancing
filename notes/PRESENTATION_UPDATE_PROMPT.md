# Update prompt for the deck (copy everything below the line, attach the deck and the 3 screenshots)

---

Update the attached deck **Scooter_rebalancing** and its speaker script. Keep the style, the layout, the
timing (9:25 in total) and every number that is not mentioned below. **Use the new numbers exactly as
given. Do not invent numbers.** Keep the `[TODO …]` placeholders visible.

Attached screenshots (from the live prototype):
- `live_demo_riders.png` — phase 1: customers ride (purple trails), vans wait;
- `live_demo_replan.png` — phase 2: vans drive in real time after a road was blocked and re-planned;
- `shared_visualizer_our_solution.png` — our solution loaded into the visualizer shared by all teams.

## All slides — team name

The team is called **Gusbugs**. Replace `[TODO team name]` with "Gusbugs" in the title, in the footer of
every slide and in the script. Do **not** use it in "Shared benchmark v2 and shared visualizer by
[TODO team name]": that placeholder is the team that made the shared benchmark, and it stays.

## Slides 1 and 14 — source code link

The instructors accept GitHub. **The repository is new**: the project moved to a new repository, and the
old link (`scooter-rebalancing-ai`) must not appear anywhere. Replace `[TODO GitLab link]` (and any old
link) with **<https://github.com/boopEvdakov/gusbugs-scooter-rebalancing>**, and the label
"Source code (GitLab)" with "Source code (GitHub)" wherever it appears. The repository is private until
the deadline and public after it.

## Slide 3 — Our agent
- ROUTE box: "A* paths · GA / annealing" (A* replaces "A* / UCS").
- Speaker script: add one sentence: "Road paths come from A* with a straight-line heuristic, which is
  admissible here because no road is shorter than the straight line."

## Slide 9 — Road closed? (Liliia, 1:10, live demo)
- Keep the three columns (248 rejected / 72.6 km / 67.7 km).
- Change the label to **LIVE DEMO · real time**.
- Add one line under the columns: "Live: click a road → every van on the road is re-planned in 1.5 s
  (A* + genetic algorithm; at night 3× more time)."
- New stage directions for the script. Keep them short and in italics:
  - *Before the talk: run `start.bat` (or `docker compose up`), open
    `http://127.0.0.1:8000/live.html?case=medium_daytime_s110`, choose "genetic algorithm", press
    "🔴 Live: our agent". Customers ride for 14 s, then the vans start. Press "Pause" right away.*
  - *On this slide: set the speed to 40x and press "Start". Click a road in front of a van (or press
    "💥 Random accident"). Point at the planner badge (generations, 1.5 s) and the ⟳ marker. At the end
    point at the official check: "complete · metric 1 · metric 2".*
- New spoken text (about 25 s, after the three numbers): "This is the visualizer that all teams share,
  with our agent plugged in. Time runs like a real clock. When I block a road now, the vans that are
  already driving report where they are, and the genetic algorithm re-plans the rest in one and a half
  seconds. At night it gets three times longer. At the end the official evaluator checks the whole trip."

## Slide 10 — Shared benchmark results
- Add a footer line: "Small cases, proven optimum (297 of 331 easy): our solver is 2.1% above the
  optimum; greedy is 137.5% above."
- Script: add one sentence: "On small cases an exact A* search proves the optimum, and our solver is
  2.1% above it on average."

## Slide 12 — Pros & Cons
- PROS:
  - "1000 of 1000 complete";
  - "Live re-planning in real time";
  - "2.1% from the optimum on small cases";
  - "Map, API, Docker, route sheets".
- CONS:
  - "Hard runs: ±10 km";
  - "Optimum known only for small cases";
  - "Easy city: static 81.5%, agent 80.7%";
  - "GA trails annealing (hard: 9–14% more km)".
- Script: replace the sentence about optimality with: "The optimum is proven only for small cases.
  On hard cases the genetic algorithm drives 9 to 14 percent more than annealing in the same time, so the
  benchmark tables use annealing, and the live demo lets you choose."

## Slide 13 — Next steps
- Replace "Exact small-case solutions · Optimality gap [TODO]" with "Exact optima for medium and hard
  cases · Lower bounds for large graphs".
- Script: "Next, we want lower bounds for the larger cities, …" (keep the rest).

## Slide 14 — Who did what
- Change the line "Shared benchmark v2 by [TODO team name]." to
  "Shared benchmark v2 and shared visualizer by [TODO team name]."
- Add a line: "Runs with one command: docker compose up."

## Slide 15 — Live demo backup
- Replace the screenshot with `live_demo_replan.png`, and add `live_demo_riders.png` as a smaller
  second image.
- Caption: "Live: customers ride, then vans drive in real time; a closure re-plans every van on the road.
  medium_daytime_s110: without reaction rejected, re-planning 23.2 km, greedy 61.2 km."
  (23.2 km is the reproducible benchmark run. The live GA is time-limited, so its km vary a little from
  run to run; do not put a live number on the slide.)
