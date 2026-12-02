# Gusbugs — English speaker script

Planned talk: 9:30. Slide 15 is the backup. [Bilingual script and Q&A](SPEECH_EN_RU.md).

1. Run `start.bat` (or `docker compose up`).
2. Open http://127.0.0.1:8000/live.html?case=medium_daytime_s110 and press "🔴 Live: our agent".
3. When the vans start (about 14 s), press "Pause".
4. Keep slide 15 (backup) ready in case the demo fails.

### Slide 1 · Title — Bogdan · 0:15

**EN.** Good afternoon. We are team Gusbugs. Imagine you open a scooter app before your commute. The city
is full of scooters, but none is within walking distance. Our project makes sure there is one.

### Slide 2 · The problem — Bogdan · 0:40

**EN.** Every morning people ride from home to metro stations and offices. During the day they go to the
centre, malls and parks; in the evening they go home or to bars. So scooters pile up where nobody needs them
next. The operator moves them with two to five vans of ten scooters each, and the vans start empty. All of it
must happen before the next time slot. Our goal has three parts:
- resolve every imbalance with the least driving;
- report when the last van finishes;
- re-plan immediately when a road is blocked during the trip.

### Slide 3 · Our agent — Bogdan · 0:40

**EN.** Our agent works in five steps:
1. It observes rides, stock, complaints and road closures.
2. A neural network predicts how many rides each zone will have in each hour.
3. Pheromone trails of past rides and UCB exploration turn that into a target number of scooters per zone.
4. A star finds the road paths, and simulated annealing finds the order of stops. We compared five
   optimisers, and annealing served the most rides in the full simulation.
5. When a road closes, the agent re-plans the rest of each van's route.

Every night it learns from the day's rides.

### Slide 4 · A living city — Rustam · 0:50

**EN.** Our simulator behaves like a real city:
- demand depends on the type of the block and the hour, plus local demand that is not visible on the map;
- rush hours make offices, metro blocks and bridges up to twice as slow;
- there are announced events, like a bridge repair, construction or a concert;
- there are accidents that the driver learns about only during the trip;
- schools and the hospital have parking limits;
- customers send complaints.

The agent never sees the hidden demand or future accidents. It learns from rides, as a real operator would.

### Slide 5 · Honest limits — Rustam · 0:30

**EN.** The cities are synthetic. Weather and seasons are not modelled, as the brief allows. We see only rides
that happened, so a customer who found no scooter is invisible to us: demand is censored. Charging is
automatic, and the tariffs are illustrative.

### Slide 6 · Neural network + exploration — Sasha · 0:50

**EN.** The network answers one question: how many rides should we expect in this zone at this hour? It uses
the zone's features, the time, the weekday and holidays. On unseen days its prediction correlates with real
demand at 0.80, against 0.62 for a single-layer perceptron. But a model needs evidence: if a street had no
scooters, zero rides there tell us nothing. So UCB1 sends a few scooters to zones we rarely observe, and
tomorrow's training data covers them too.

### Slide 7 · ACO pheromones + Shapley — Sasha · 0:45

**EN.** A ride tells us where scooters will go. Frequent trips strengthen a corridor, and every night the trail
evaporates, so old habits fade. We switched every feature on and off in all 128 combinations and measured each
one's fair share with Shapley values:
- exploration adds 6.4 percentage points of served rides;
- pheromones add 2.1;
- annealing routes add 1.7;
- the network adds 1.5.

All on, we serve 72.2 percent of requests; all off, 59.2.

### Slide 8 · Van routing — Liliia · 0:50

**EN.** Routing has two parts.
1. A star finds the path between two stops on the road graph. The weight of a road is its travel time, which
   depends on the hour.
2. The order of stops and the number of scooters per stop must respect hard constraints: ten scooters per
   van, a two-hour shift and the quiet zones.

We compared five optimisers on the same tasks. Annealing, Tabu and GA were within a few percent, while greedy
and Ant System were clearly worse. So we chose by the full city: over all four weeks with annealing the agent
served 68.3 percent of rides, against 66.8 with Tabu and 66.6 with GA, with zero violations.

### Slide 9 · Road closed — live demo — Liliia · 1:10

**EN (first part, ~20 s).** On the shared benchmark the closures were not told to our solver in advance.
- Without any reaction, 248 of 330 hard plans were rejected: a van drove into a closed road.
- A detour alone completed every plan, at 72.6 kilometres on average.
- Re-planning the remaining stops completed every plan too, and cut that to 67.7.

*Switch to the browser: speed 40x, press "Start". Click a road in front of a van. Point at the planner badge
and the ⟳ marker. About 25 seconds.*

**EN (during the demo).** This is the visualizer all teams share, with our agent plugged in, and time runs like
a real clock. I block a road now. The vans already driving report where they are, and annealing re-plans the
rest in one and a half seconds; at night it gets three times longer. At the end the official evaluator checks
the whole trip.

### Slide 10 · Shared benchmark results — Stas · 1:00

**EN.** Every leg of our solutions has an explicit road path, and the official evaluator checks it. All 1000
of our solutions are complete. Compared with the greedy baseline, the average distance falls:
- on easy, from 18.4 to 8.1 kilometres;
- on medium, from 71.8 to 26.0;
- on hard, from 216.5 to 71.9.

On hard the last van finishes at 52 minutes instead of 112. We are better on both metrics in 985 of 991
cases. And how far are we from perfect? On small cases an exact A star search proves the optimum, and our
solver is on average 2.1 percent above it.

### Slide 11 · Product value — Stas · 0:40

**EN.** Back to the full-day city, hard scenario, three demand seeds. The share of rides served grows from 55.9
to 66.9 percent. That is plus 11 percentage points, with zero constraint violations, and plus 3.2 thousand
roubles of profit per day, or 15 percent, at illustrative tariffs. A separate experiment places the van depots:
three well-placed depots cut van kilometres by 40 percent and add 1.6 thousand roubles a day.

### Slide 12 · Pros & Cons — Stas · 0:30

**EN.**
- **Pros:** complete solutions in all 1000 cases, real-time re-planning, 2.1 percent from the optimum on small
  cases, and one method in both simulations: A star plus annealing.
- **Cons:** on hard cases annealing runs can differ by about ten kilometres; we know the optimum only for small
  cases; on the easiest city a static layout is slightly better, 81.5 against 81.2 percent; and after a city
  event ends, the agent on medium recovers more slowly.

### Slide 13 · Future work — Bogdan · 0:30

**EN.** Next steps:
- exact optima and lower bounds for the larger cities;
- estimating the demand we never see, when a station runs empty in the middle of an hour.

We also plan to grow our API for integrations. Today it already accepts maps, user complaints and scooter
telemetry, returns van plans and re-plans live. Next come:
- authentication and webhooks;
- importing the standard GBFS feed of scooter positions;
- sending tasks straight to drivers' apps and bonus offers to the rider app.

### Slide 14 · Team and code — Bogdan · 0:20

*While showing the repository / показывая репозиторий:*

**EN.** This slide shows who did what. The code is on GitHub, with instructions in English and in Russian,
so that Russian operators can adopt it more easily, and it starts with one command in Docker. We used the
shared benchmark and visualizer of another team, and LLM coding assistants as the rules allow. Thank you —
we are happy to take your questions.

### Slide 15 · Backup (outside the 10 minutes) — Liliia

**EN.** If the live demo fails: this is a recording of the same case. Without any reaction the plan is rejected;
with re-planning the trip is complete at 23.2 kilometres, against 61.2 for greedy.
