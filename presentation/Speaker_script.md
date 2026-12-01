# Smart rebalancing and routing of shared scooters

**Team:** [TODO team name] · **Source code:** [TODO GitLab link]  
**Defense:** 9:25 including the live demo, with a 0:35 buffer before Q&A. Stage directions in italics are silent. The backup slide is outside the timed talk.

| Speaker | Slides | Total |
|---|---|---|
| Bogdan | 1–3, 13–14 | 2:15 |
| Rustam | 4–5 | 1:20 |
| Sasha | 6–7 | 1:35 |
| Liliia | 8–9 | 2:00 |
| Stas | 10–12 | 2:15 |

### Slide 1 · Bogdan · 0:15 · 0:00–0:15

Imagine opening a scooter app before your commute. The city has plenty of scooters, but none are within walking distance. How can an operator change that before the next rush?

### Slide 2 · Bogdan · 0:40 · 0:15–0:55

Morning commuters take scooters from homes to metro stations and offices. During the day, activity moves toward the centre, malls and parks. In the evening people head home or out to bars. The operator has 2–5 vans, each starting empty and carrying up to 10 scooters. Before the next time slot, we need to move the surplus to the places that will need it. We minimise total driving distance, track when the last van finishes, and respond if a road closes in transit.

### Slide 3 · Bogdan · 0:40 · 0:55–1:35

Our city agent observes rides, scooter availability, complaints and announced closures. Each night it learns from completed rides. A neural network forecasts departures by zone and hour. Trip history helps us anticipate where scooters will arrive, and exploration sends some to places where our observations are thin. The planner converts a shortage into pickups and deliveries, then routes the vans. The shared routing benchmark supplies station targets directly, so there we start at the routing step. If a road closes, we revisit the unfinished work.

### Slide 4 · Rustam · 0:50 · 1:35–2:25

Consider a residential street near a metro station. Its morning departures can be very different from those of a park, even when both have the same number of scooters. Our simulator combines place type and hour with local demand patterns hidden from the operator. Rush-hour traffic can double travel time in offices and on bridges. We distinguish a scheduled bridge repair or a concert from an accident that a driver learns about during a trip. Schools and hospitals have parking limits. Customers can report problems. The demand model learns from rides; the dispatcher can also use those reports.

### Slide 5 · Rustam · 0:30 · 2:25–2:55

These are synthetic cities. The shared benchmark covers weekdays. Our separate city experiment also has weekends and holidays. Weather and seasonal effects remain outside the model. A customer who finds an empty station may leave without recording a ride, which makes the observed demand incomplete. Charging is automatic, as the brief allows. Fares and van costs illustrate trade-offs rather than actual operator earnings.

### Slide 6 · Sasha · 0:50 · 2:55–3:45

The network answers a practical question: how many rides should we expect in this zone at this hour? It uses local features, time, weekday and holiday information. On unseen days its predictions reached a correlation of 0.80 with simulated demand, compared with 0.62 for a single-layer perceptron. R² rose from 0.15 to 0.44. The model still needs evidence. If an empty street records no rides, demand there is unknown. UCB1 gives rarely observed zones a chance to receive a scooter, so tomorrow's training data includes places the operator might otherwise overlook.

### Slide 7 · Sasha · 0:45 · 3:45–4:30

A ride gives us a direction as well as a departure. Frequent trips strengthen a corridor; evaporation each night reduces the influence of older trips. This lets the planner anticipate incoming scooters before asking a van to visit. The chart measures each feature's average contribution across combinations on a medium city scenario. Exploration contributed +6.00 percentage points of served demand and pheromones +2.14. Rider bonuses had a small negative contribution here. With all features enabled, 70.8% of requests were served, compared with 59.2% with them all disabled.

### Slide 8 · Liliia · 0:50 · 4:30–5:20

Routing has two parts. On the road graph we use A* or uniform-cost search to connect stops, accounting for the applicable traffic conditions. The other part chooses the order of visits and how many scooters to move. A van must have room before a pickup and stock before a delivery. Our city planner also checks the shift. We compared five optimisers on the same daytime tasks. Lower cost rewards shorter routes and fewer undelivered scooters. Greedy scored 119.2, GA scored 72.7, and simulated annealing reached 49.2. That last result motivated using annealing for the shared benchmark.

### Slide 9 · Liliia · 1:10 including demo · 5:20–6:30

*Before the talk, run `start.bat`. Open the following route in the local browser and let it finish solving: `http://127.0.0.1:8000/bench_v2.html?case=medium_daytime_s110&solve=1&run=replan`. Leave the player paused before the closure. If the tab is unavailable during the talk, use slide 15 and return to slide 10.*

Across 330 hard cases, freezing the original routes led to 248 rejected plans. Keeping the stops and taking a detour completed every case at 72.6 kilometres on average. Re-planning the remaining stops also completed every case and reduced that average to 67.7 kilometres.

*Switch to the preloaded medium example. Start playback, pause just after the road turns red, and point to the moving vans. Select the frozen plan, then the re-planned version. Allow 25 seconds for these actions.*

Here is the distinction on the map. The van can finish a road it already entered. Once the closure is announced, a fresh entry is forbidden. We keep the work already done and update what the vans do next. The route sheet shows which roads they actually took.

### Slide 10 · Stas · 1:00 · 6:30–7:30

Every leg in the main comparison has an explicit road path. The official evaluator checks it and verifies that the final stocks match the targets. All 1000 of our solutions are complete. On easy cases the average distance falls from 18.39 to 8.12 kilometres, on medium from 71.80 to 25.95, and on hard from 216.46 to 71.88. The smaller chart shows the time when the last van finishes. On hard it falls from 112.1 to 52.2 minutes. Looking at individual cases, our solver improves both measures in 985 of the 991 ordinary scenarios. The remaining cases in the full set are controls. Greedy gives us a reproducible baseline; the comparison does not establish a global optimum.

### Slide 11 · Stas · 0:40 · 7:30–8:10

Now switch from a single dispatch to the full-day city experiment. On hard, across 3 demand seeds, the share of requests served increased from 55.9% to 64.8%. That is +8.9 percentage points, with 0 constraint violations for our agent. At illustrative tariffs, profit rose by +2.9k roubles per day, or +13%. In a separate depot-placement experiment, 3 optimally placed depots reduced van distance by 36% and added 1.5k roubles per day before extra site costs. We checked the placement objective by brute force.

### Slide 12 · Stas · 0:35 · 8:10–8:45

The prototype has an interactive map, an API and route sheets that an evaluator can replay. The full benchmark checks feasibility, and the algorithm comparisons show where our choices help. On the easiest city, the static layout serves 81.5% against our 80.7%. GA also lost to annealing on the daytime routing task. On hard cases, annealing runs can differ by about ±10 kilometres. We have strong feasible solutions, with room to improve and no proof of optimality.

### Slide 13 · Bogdan · 0:25 · 8:45–9:10

We are checking small cases against exact solutions to measure the gap to optimality. Next, we want to estimate what happens after a station runs out midway through an hour, learn when an extra van pays for itself, and validate weather and weekend patterns against observations.

### Slide 14 · Bogdan · 0:15 · 9:10–9:25

These are our speaking areas and responsibilities. The shared benchmark credit and source repository belong on this slide. We used LLM coding assistants as permitted. Thank you. We welcome your questions.

*Before submission, replace [TODO team name] in the footer and title, identify the shared-benchmark team separately, fill [TODO GitLab link], and complete [TODO: confirm per member] from the actual contribution of each person.*

### Slide 15 · Liliia · Backup only · Outside the timed talk

This is the prototype replay for medium_daytime_s110. The frozen plan attempts to enter a closed road and is rejected. Re-planning finishes the deliveries in 23.2 kilometres, compared with 61.2 kilometres for greedy.
