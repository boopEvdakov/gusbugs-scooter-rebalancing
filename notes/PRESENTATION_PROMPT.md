# Prompt for the presentation (copy everything below the line)

---

You are making a 16:9 slide deck and a speaker script for a 10-minute university hackathon defense
(Innopolis University, "Introduction to AI", Fall 2026). Topic: **Smart rebalancing and routing of
shared scooters**. Five speakers, about 2 minutes each, then 5 minutes of Q&A. The timing is strict.
Planned total: **9:25** (Bogdan Polyakh 2:15, Rustam Gaynutdinov 1:20, Aleksandr Voronin 1:35, Liliia Shagidulinna 2:00 including a live demo,
Stanislav Saraev 2:15), which leaves a 35-second buffer. Keep each script within its slide time.

## Style

- Take the visual style (colours, fonts, shapes, mood) from the reference images I attach. Do not copy
  their content.
- One idea per slide. Big numbers, short phrases, no paragraphs. At most 25 words of body text per slide.
- Every chart gets a one-line takeaway as the slide title, for example "Our solver drives 66% fewer km".
- Footer on every slide: team name and slide number.
- Do not use logos or brand names of real companies (no Whoosh, Urent or Yandex logos), and no stock
  photos of real people.
- **Use every number exactly as given. Do not invent, round differently or add numbers.**
  If something is marked [TODO], keep it visible as [TODO] for us to fill in.

## Output

1. The slides (titles, text, charts or diagrams as described).
2. A speaker script per slide: what the speaker says, in English, about 130 words per minute, plus the
   slide's target time. Keep the speaker's name on each script block.

## Slides

### 1. Title — Bogdan Polyakh (0:15)
- Title: **Smart rebalancing and routing of shared scooters**
- Team: Gusbugs. Members: Bogdan Polyakh, Rustam Gaynutdinov, Aleksandr Voronin, Liliia Shagidulinna, Stanislav Saraev.
- Source code: [TODO GitLab link]
- Small line: Introduction to AI, Fall 2026, Innopolis University

### 2. The problem — Bogdan Polyakh (0:40)
- Title: "Scooters end up where nobody needs them"
- Three short points with icons:
  - Morning: homes → metro and offices. Daytime: centre, malls, parks. Evening: back home and to bars.
  - The operator moves scooters with **2–5 vans of 10 scooters** each (the vans start empty) before every
    time slot.
  - The city is a road graph whose travel times change with traffic, and roads get closed by accidents
    and repairs while the vans are driving.
- Goal line: **resolve every imbalance with the least total van distance, report the time of the last
  van, re-plan when a road closes.**

### 3. Our agent — Bogdan Polyakh (0:40)
- Title: "A learning agent that observes, predicts, plans and re-plans"
- Diagram (left to right, arrows), one box per step:
  1. **Observe:** scooters, rides, complaints, road closures
  2. **Predict demand:** neural network (MLP), zone × hour
  3. **Decide targets:** ACO pheromones + UCB exploration
  4. **Route vans:** A* / UCS on the traffic graph + GA / simulated annealing
  5. **Re-plan:** a road closes during the trip → re-plan the rest
- Under the diagram: "Learns every night from the day's rides."

### 4. A living city — Rustam Gaynutdinov (0:50)
- Title: "Our simulated city behaves like a real one"
- Grid of 6 small tiles (icon + 4–6 words each):
  - Demand by place type and hour (homes, metro, offices, malls, parks, nightlife)
  - Hidden local demand not visible on the map
  - Traffic: rush hours, offices and bridges twice as slow
  - City events: bridge repair, construction, concert
  - Unannounced accidents during van trips
  - Quiet zones (schools, hospital) and user complaints
- Bottom line: "The agent never sees the hidden truth or future accidents. It learns from rides only."

### 5. What the city model still lacks — Rustam Gaynutdinov (0:30)
- Title: "Honest limits of the simulation"
- Bullets:
  - Weather, weekends and seasons are not modelled (simplifications of the brief).
  - Lost customers are invisible: we only see rides that happened (censored demand).
  - Tariffs and van costs are illustrative.
  - Batteries are recharged automatically (brief simplification).

### 6. Where is demand? Neural network + exploration — Aleksandr Voronin (0:50)
- Title: "A small neural network finds high- and low-demand zones"
- Left: MLP (zone, hour, weekday, holiday → expected rides).
  Comparison bar chart on unseen days:
  - MLP: correlation **0.80**, R² **0.44**
  - Single-layer perceptron (baseline): correlation **0.62**, R² **0.15**
- Right: **UCB1 exploration.** A few scooters are sent to rarely-observed zones, because zero rides in a
  zone with no scooters says nothing about demand.

### 7. ACO pheromones — Aleksandr Voronin (0:45)
- Title: "Rides leave pheromone trails, and the trails show where scooters will go"
- Diagram: rides as ants → pheromone on corridors → evaporation every night → target number of scooters
  per zone.
- Horizontal bar chart "What each feature adds (Shapley values, served share, p.p.)":
  - Exploration (UCB) **+6.00**
  - ACO pheromones **+2.14**
  - GA routes **+1.44**
  - Neural network **+1.16**
  - City events **+0.85**
  - Quiet zones **+0.18**
  - Rider bonuses **−0.16**
- Takeaway line: "All features on: 70.8% of rides served; all off: 59.2%."

### 8. Van routing — Liliia Shagidulinna (0:50)
- Title: "Routes on a road graph with traffic"
- Left: the road graph; **A\*** / **Uniform-Cost Search** gives the path between stops, and every leg's
  travel time uses the traffic of the minute the van drives it.
- Right: the order of stops and the number of scooters per stop, under hard constraints (capacity 10,
  shift length).
  Bar chart "Rebalancing before a time slot, cost (lower is better)":
  - Greedy **119.2**
  - GA (PMX) **72.7**
  - Ant System **62.1**
  - Tabu Search **52.4**
  - Simulated annealing **49.2**
- Line: "We compared five optimisers on the same tasks; simulated annealing wins on rebalancing."

### 9. A road closes during the trip — Liliia Shagidulinna (1:10, includes the live demo)
- Title: "Road closed? The plan is rebuilt on the fly"
- Three columns (shared benchmark, hard group, 330 cases; the solver is not told about the closure in
  advance):
  - **No reaction:** 248 of 330 plans rejected (van drives into a closed road)
  - **Detour only:** all complete, 72.6 km
  - **Re-planning the remaining stops:** all complete, **67.7 km**
- Small label: **LIVE DEMO**. The speaker switches to the prototype here.

### 10. Shared benchmark results — Stanislav Saraev (1:00)
- Title: "On the shared benchmark our solver drives 54–66% fewer km than the baseline"
- Subtitle: shared benchmark v2, 1000 cases, every solution checked by the official evaluator, explicit
  road paths for every leg.
- Grouped bar chart, distance (km), greedy vs ours:
  - Easy (331 cases): 18.39 vs **8.12** (−54%)
  - Medium (330): 71.80 vs **25.95** (−63%)
  - Hard (330): 216.46 vs **71.88** (−66%)
- Second small chart, time of the last van (min), greedy vs ours: easy 25.0 vs **13.1**, medium 61.8 vs
  **29.0**, hard 112.1 vs **52.2**.
- Footnote: "All 1000 of our solutions are complete. Better on both metrics in 985 of 991 cases."

### 11. Product value and scaling — Stanislav Saraev (0:40)
- Title: "More rides served, more revenue, fewer van km"
- Three big numbers (our full-day city simulation, hard scenario, 3 demand seeds):
  - **+8.9 p.p.** rides served (55.9% → 64.8%)
  - **+2.9k ₽ / day** profit (+13%)
  - **0** constraint violations
- Scaling line: "3 optimally placed van depots: −36% van km and +1.5k ₽ per day (p-median, simulated
  annealing, checked by brute force)."
- Tiny footnote: "Tariffs are illustrative."

### 12. Pros & Cons — Stanislav Saraev (0:35)
- Two columns.
- **Pros:**
  - Works on the shared benchmark: 1000 of 1000 complete solutions.
  - Re-plans when a road closes during the trip.
  - Every course algorithm is measured against a baseline.
  - Live prototype with map, API and route sheets.
- **Cons:**
  - Simulated annealing is not fully converged on hard cases (±10 km between runs).
  - No proof of optimality yet.
  - On the easiest city a static layout serves slightly more rides (81.5% vs 80.7%).
  - GA is weaker than simulated annealing on rebalancing.

### 13. Future work — Bogdan Polyakh (0:25)
- Title: "Next steps"
- Bullets:
  - Exact optimal solutions for small cases → measure our gap to the optimum.
  - Estimate the demand we never see (stock-outs in the middle of an hour).
  - Decide when an extra van pays off.
  - Weather and weekends.

### 14. Team and responsibilities — Bogdan Polyakh (0:15)
- Title: "Who did what"
- Table, one row per member: name | area of responsibility | what they built [TODO: confirm per member]
  - Bogdan Polyakh: introduction, problem, agent design
  - Rustam Gaynutdinov: city environment (demand, events, traffic, incidents) and its limits
  - Aleksandr Voronin: ACO pheromones, demand neural network, exploration
  - Liliia Shagidulinna: van route planning and re-planning
  - Stanislav Saraev: benchmarks, scaling, product value
- Line: "Extra functionality of other teams used: shared benchmark v2 by Всеmogущие."
- Line: "Source code: [TODO GitLab link]." Line: "LLM coding assistants were used, as the rules allow."

## Backup slide (after the end, not counted in the 10 minutes)

### 15. Live demo backup
- A placeholder for a screenshot or short video of the prototype: the map of a shared-benchmark case,
  vans moving along roads, a closed road (red ⛔), and the metrics table (greedy vs ours vs re-planning).
- Caption: "Case medium_daytime_s110: without reaction the plan is rejected; with re-planning 23.2 km
  vs 61.2 km for greedy."
