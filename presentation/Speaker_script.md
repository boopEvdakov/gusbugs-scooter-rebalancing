# Smart rebalancing and routing of shared scooters

**Team:** Gusbugs · **Source code (GitHub):** [https://github.com/boopEvdakov/gusbugs-scooter-rebalancing](https://github.com/boopEvdakov/gusbugs-scooter-rebalancing)  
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

Our agent observes rides, stock, complaints and closures. Each night a neural network learns departures by zone and hour. Trip history predicts arrivals, and exploration samples rarely observed zones. The shared benchmark supplies targets directly. Road paths come from A* with a straight-line heuristic, which is admissible here because no road is shorter than the straight line. The optimiser orders pickups and deliveries. If a road closes, we preserve completed work and re-plan the remaining stops.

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

*Before the talk: run `start.bat` (or `docker compose up`). Open `http://127.0.0.1:8000/live.html?case=medium_daytime_s110`, choose “genetic algorithm”, press “🔴 Live: our agent”, wait 14 s while customers ride, then press “Pause” as soon as the vans start.*

Across 330 hard cases, freezing the original routes led to 248 rejected plans. Keeping the stops and taking a detour completed every case at 72.6 kilometres on average. Re-planning the remaining stops also completed every case and reduced that average to 67.7 kilometres.

*On this slide: set speed to 40x and press “Start”. Click a road ahead of a van or press “💥 Random accident”. Point to generations and 1.5 s on the planner badge and to the ⟳ marker. Finish on the official check: “complete · metric 1 · metric 2”. Slide 15 is the offline backup.*

This is the visualizer that all teams share, with our agent plugged in. Time runs like a real clock. When I block a road now, the vans that are already driving report where they are, and the genetic algorithm re-plans the rest in one and a half seconds. At night it gets three times longer. At the end the official evaluator checks the whole trip.

### Slide 10 · Stas · 1:00 · 6:30–7:30

The official evaluator checks each road path and final stock. All 1000 of our solutions are complete. On easy cases the average distance falls from 18.39 to 8.12 kilometres, on medium from 71.80 to 25.95, and on hard from 216.46 to 71.88. The smaller chart shows when the last van finishes. On hard that falls from 112.1 to 52.2 minutes. Our solver improves both measures in 985 of the 991 ordinary scenarios. On small cases an exact A* search proves the optimum, and our solver is 2.1% above it on average. That comparison covers 297 of 331 easy cases. Greedy is 137.5% above the optimum on the same cases.

### Slide 11 · Stas · 0:40 · 7:30–8:10

Now switch from a single dispatch to the full-day city experiment. On hard, across 3 demand seeds, the share of requests served increased from 55.9% to 64.8%. That is +8.9 percentage points, with 0 constraint violations for our agent. At illustrative tariffs, profit rose by +2.9k roubles per day, or +13%. In a separate depot-placement experiment, 3 optimally placed depots reduced van distance by 36% and added 1.5k roubles per day before extra site costs. We checked the placement objective by brute force.

### Slide 12 · Stas · 0:35 · 8:10–8:45

We have live re-planning, Docker and replayable route sheets. In the easy city, a static layout serves 81.5% against our 80.7%. Hard annealing runs vary by about ±10 kilometres. The optimum is proven only for small cases. On hard cases the genetic algorithm drives 9 to 14 percent more than annealing in the same time, so the benchmark tables use annealing, and the live demo lets you choose.

### Slide 13 · Bogdan · 0:25 · 8:45–9:10

Next, we want lower bounds for the larger cities, so we can judge the gap to optimality on medium and hard cases. We also want to estimate demand after a station runs out midway through an hour, learn when an extra van pays for itself, and validate weather and weekend patterns against observations.

### Slide 14 · Bogdan · 0:15 · 9:10–9:25

We’re Gusbugs. The slide credits the team behind the shared benchmark and visualizer. Our source is on GitHub, and Docker Compose starts the prototype. We used LLM coding assistants as permitted. Thank you.

*Credits to confirm: Shared benchmark v2 and shared visualizer by [TODO team name]. Complete [TODO: confirm per member] with each person’s actual contribution. The Gusbugs repository is private until the deadline and public afterwards.*

### Slide 15 · Liliia · Backup only · Outside the timed talk

Customers ride first, then vans drive in real time. A closure triggers re-planning for every van on the road. In the reproducible medium_daytime_s110 benchmark, the frozen plan is rejected. Re-planning completes the trip in 23.2 kilometres, compared with 61.2 kilometres for greedy. The time-limited live genetic algorithm can produce a slightly different distance each run.
