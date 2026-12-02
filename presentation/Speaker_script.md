# Gusbugs — English speaker script

9:20 including both live demos. [Bilingual script, demo setup and Q&A](SPEECH_EN_RU.md).

### Slide 1 · Title — Bogdan · 0:15

**EN.** Good afternoon, we are team Gusbugs. Imagine you open a scooter app before your commute. The city is
full of scooters, but none is within walking distance. Our project makes sure there is one.

### Slide 2 · The problem — Bogdan · 0:35

**EN.** In the morning people ride from home to the metro and offices; during the day to the centre, malls and
parks; in the evening home or to bars. So scooters pile up where nobody needs them next. The operator moves
them with two to five vans of ten scooters each, which start empty, and must finish before the next time slot.
Our goal has three parts:
- resolve every imbalance with the least driving;
- report when the last van finishes;
- re-plan at once when a road is blocked during the trip.

### Slide 3 · Van routing on a road graph — Liliia · 0:40

**EN.** We start with the shared benchmark that all teams use: 1000 cities as road graphs, stations with too
many or too few scooters, and vans of ten. Routing has two parts.
1. **The path between two stations:** A star, with the straight line as its heuristic. No road is shorter than
   a straight line, so A star always finds the shortest path.
2. **The order of stops:** a nearest-neighbour start, then simulated annealing, which improves the plan by
   small moves and sometimes accepts a worse one so it does not get stuck.

We also tried a genetic algorithm. With the same computing time, annealing drove 9 to 14 percent less on
hard cities, so annealing is our choice.

### Slide 4 · A road closes during the trip — live demo 1 — Liliia · 1:10

**EN (~20 s).** The hardest part of the brief: a road closes while the vans are already driving, and the solver
was not told in advance.
- Without any reaction, 248 of 330 hard plans were rejected, because a van drove into a closed road.
- A detour alone completed every plan, at 72.6 kilometres on average.
- Re-planning the remaining stops completed every plan too, and cut that to 67.7.

*Switch to demo tab 1: speed 40x, press "Start", click a road in front of a van; point at the planner badge and
the ⟳ marker (~25 s).*

**EN (during the demo).** This is the visualizer all teams share, with our agent plugged in, and time runs like a
real clock. I block this road now. The vans already driving report where they are, and annealing re-plans the
rest in one and a half seconds; at night it gets three times longer. At the end the official evaluator checks
the whole trip.

### Slide 5 · Shared benchmark results — Liliia · 0:35

**EN.** All 1000 of our solutions are complete, with explicit road paths that the official evaluator checks.
Against the greedy baseline we drive 54 percent less on easy, 63 on medium and 66 on hard, and on hard the
last van finishes at 52 minutes instead of 112. How far from perfect are we? On small cases an exact A star
search proves the optimum, and we are on average only 2.1 percent above it.

### Slide 6 · "But we did not stop there": a living city — Rustam · 0:45

**EN.** But we decided not to stop there. A real operator does not get a list of surpluses: it has to guess
them. So we built our own city, a twelve-by-twelve grid with a river and three bridges:
- demand depends on the block type and the hour, plus local demand that the map does not show;
- rush hours make offices, the metro and bridges up to twice as slow;
- there are announced events, like a bridge repair, construction or a concert;
- accidents happen during the trip;
- customers send complaints.

The agent never sees the hidden demand or future accidents. It learns only from rides.

### Slide 7 · Planning in a living city — Rustam · 0:50

**EN.** In this city the planner has more rules to respect:
- **quiet zones:** no scooters at schools during lessons, at most two at the hospital;
- **construction:** no parking inside the fenced blocks;
- **announced closures:** a detour from the start;
- **an accident in the middle of a trip:** the van stops at the block where the news reaches it, and the rest
  is re-planned.

We compared five optimisers inside the whole city. With annealing the agent served the most rides: 68.3
percent, against 66.8 with Tabu and 66.6 with GA. What is still missing: weather and seasons; demand we never
see, when a customer finds no scooter; and real tariffs.

### Slide 8 · Where demand is: neural network + exploration — Sasha · 0:40

**EN.** First we predict demand. A small neural network takes the block, the hour, the weekday and holidays
and says how many rides to expect. On unseen days it correlates with true demand at 0.80; a single-layer
perceptron gets 0.62. But a street with no scooters shows zero rides even if people wanted them. So UCB1, the
exploration rule from Monte Carlo tree search, sends a few scooters to blocks we rarely observe, and the next
night the network learns from them too.

### Slide 9 · ACO pheromones + what each feature is worth — Sasha · 0:35

**EN.** Rides also tell us where scooters will go: like ants, every ride leaves a pheromone trail on its
corridor, and every night it evaporates. We switched seven features on and off in all 128 combinations and
measured each one's fair share with Shapley values:
- exploration adds 6.4 points of served rides;
- pheromones add 2.1;
- annealing routes add 1.7;
- the network adds 1.5.

All on: 72 percent served; all off: 59.

### Slide 10 · Our benchmarks + live demo 2 — Sasha · 0:50

**EN (~25 s).** On our three city benchmarks the agent serves 71 percent of rides on medium and 68 on hard,
against 61 and 59 for a static layout, with zero violations. On the easy city, where the map explains
everything, a static layout is about as good. We also tuned the agent with particle swarm optimisation, PSO:
it found one more point of served rides but no more profit, so we kept our defaults.

*Switch to demo tab 2: press ⏯, click a block in front of a van (~25 s).*

**EN (during the demo).** Here is the same idea in our city: the whole simulation has run up to this morning
trip. I block this block now; the vans stop where they are, and the agent re-plans around it in a fraction of a
second.

### Slide 11 · Tools for the operator — Stas · 0:45

**EN.** Now, what the operator gets beyond routes.
- **Where to put depots:** a p-median problem, solved by annealing and checked by brute force. Three
  depots closer to the centre cut van kilometres by 40 percent and add 1.6 thousand roubles a day.
- **Shortage alerts:** for example, "day 16, morning: district A3 ran out of scooters in 86 percent of hours,
  about 6 riders missed".
- **How many scooters to buy:** going from 150 to 225 scooters serves 9 more points of rides. But with one corner
  depot the vans eat the gain, and profit stays flat. With the three depots it works: plus 2.4 thousand roubles
  a day, about 32 roubles per added scooter per day. Divide the scooter's price by that, and you have the payback.

### Slide 12 · Scaling, API and future work — Stas · 0:40

**EN.** For the business: in the full-day city, hard scenario, the agent serves 66.9 percent of rides instead of
55.9, plus 11 points, and earns 3.2 thousand roubles more per day, plus 15 percent, at illustrative tariffs.
Our API already accepts maps, user complaints and scooter telemetry, returns van plans and re-plans live. Next we
plan to extend it for integrations with apps and services:
- authentication and webhooks;
- import of the standard GBFS feed;
- tasks straight to the drivers' app and bonus offers to the rider app.

Pilot plan: two weeks in shadow mode, then an A/B test on half of the districts, then full launch.

### Slide 13 · Pros & Cons — Stas · 0:30

**EN.**
- **Pros:** complete solutions in all 1000 shared cases, real-time re-planning, 2.1 percent from the optimum on
  small cases, and one method in both simulations: A star plus annealing.
- **Cons:** on hard cases annealing runs differ by about ten kilometres; we know the optimum only for small cases;
  on the easiest city a static layout is slightly better; and after a city event, the agent on medium recovers
  more slowly.

### Slide 14 · Team, code, QR codes — Bogdan · 0:30

**EN.** This slide shows who did what. Scan the QR codes for our code on GitHub. The instructions are in English
and in Russian, so that Russian operators, our potential partners, can adopt it more easily, and it starts with
one command in Docker. We used the shared benchmark and visualizer of another team, and LLM coding assistants as
the rules allow. Thank you — we are happy to take your questions.

### Slide 15 · Backup (outside the 10 minutes)

**EN.** If a live demo fails: these are recordings of the same cases. In the shared benchmark, without any
reaction the plan is rejected; with re-planning it is complete at 23.2 kilometres, against 61.2 for greedy.
