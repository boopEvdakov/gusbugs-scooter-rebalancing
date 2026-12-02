"""Van (truck) routing with HARD constraints, distances from A* on the road graph.

Hard constraints (can never be violated by a produced plan):
  * van capacity (scooters on board <= cap at every moment)
  * number of vans
  * shift length: driving time + time per stop + time per scooter handled <= shift
A chromosome is a PERMUTATION of tasks (order of service). A decoder turns it into
routes and only accepts a task for a van if all constraints still hold; a task that
fits no van is left UNSERVED (in the simulation it really does not happen).

    fitness(perm) = total_km + PENALTY * unserved_scooters        (minimize)

Optimizers compared on the same decoder (all from the course):
  * Genetic Algorithm: tournament selection, PMX crossover, swap/inversion mutation,
    elitism (Week 9-10)  <- default router
  * Ant System (Week 11), Simulated Annealing and Tabu Search (Week 6), greedy (Week 5)
"""
import math

import numpy as np

SPEED_KMH = 20.0
STOP_MIN = 4.0          # parking / walking to the scooters
PER_SCOOTER_MIN = 1.5   # loading or unloading one scooter
RELOAD_MIN = 10.0       # reloading charged scooters at the depot
PENALTY_KM = 5.0        # fitness penalty per unserved scooter (km-equivalent)


def drive_min(km):
    return km / SPEED_KMH * 60.0


class VanProblem:
    """kind='depot': task = (zone, qty) served from/to the depot (morning deployment of
         charged scooters / night collection). When the van is empty (full) it returns to
         the depot to reload (unload).
       kind='pd': pickup & delivery, scooters are interchangeable. task = (zone, +qty) means
         "pick up to qty surplus scooters here", (zone, -qty) "drop up to qty here".
         On-board load must stay in [0, cap]; a drop delivers min(qty, load)."""

    def __init__(self, D, depot, tasks, cap, n_vans, shift_min, kind, stop_min=STOP_MIN,
                 per_scooter_min=PER_SCOOTER_MIN, reload_min=RELOAD_MIN, clock=None):
        """clock (optional): travel times that depend on the time of day (traffic) - an object with
        minutes(a, b, t) and km(a, b, t), t = minutes since the van left. Without it: km / speed."""
        self.stop_min, self.per_min, self.reload_min = stop_min, per_scooter_min, reload_min
        self.clock = clock
        if clock is not None:
            D = clock.tables(0)[1]
        self.D, self.depot, self.cap = D, depot, cap
        self.n_vans, self.shift = n_vans, shift_min
        self.kind = kind
        self.tasks = tasks
        self.n = len(tasks)
        self.zone = np.array([t[0] for t in tasks], int)
        self.qty = np.array([t[1] for t in tasks], int)
        idx = np.append(self.zone, depot)                 # index n = depot
        self.edge = D[np.ix_(idx, idx)]
        self.total_drop = -self.qty[self.qty < 0].sum() if kind == "pd" else 0

    def _leg(self, a, b, t):
        """(minutes, km) of the leg a -> b for a van leaving at minute t of its shift."""
        if self.clock is None:
            km = self.D[a, b]
            return drive_min(km), km
        return self.clock.minutes(a, b, t), self.clock.km(a, b, t)

    # ----------------------------------------------------------- decoder
    def decode(self, perm):
        """Feasible-by-construction plan. Returns (routes, km, done) where
        routes[v] = list of (zone, delta) events (delta>0 pick, <0 drop, 0 depot) and
        done[i] = scooters actually handled for task i."""
        D, depot, cap = self.D, self.depot, self.cap
        done = np.zeros(self.n, int)
        routes, total_km = [], 0.0
        perm = list(perm)
        k = 0
        need_left = self.total_drop                          # pd: drops still open
        for v in range(self.n_vans):
            if k >= len(perm):
                break
            cur, t, km = depot, 0.0, 0.0
            load = cap if self.kind == "depot" else 0
            route = [(depot, 0)]
            while k < len(perm):
                i = perm[k]
                z, q = self.zone[i], self.qty[i]
                add_km, add_t, reload = 0.0, 0.0, False
                frm = cur
                if self.kind == "depot":
                    if q > load:                              # back to depot first
                        lm, lk = self._leg(cur, depot, t)
                        add_km += lk
                        add_t += lm + self.reload_min
                        frm, reload = depot, True
                    amt = q
                else:
                    if q > 0:
                        amt = min(q, cap - load, need_left - load)
                    else:
                        amt = -min(-q, load)
                    if (q > 0 and amt <= 0) or amt == 0:      # useless visit right now
                        k += 1
                        continue
                lm, lk = self._leg(frm, z, t + add_t)
                add_km += lk
                add_t += lm + self.stop_min + self.per_min * abs(amt)
                # pick-up & delivery: keep time to unload everything still on board
                reserve = self.per_min * (load + amt) if self.kind == "pd" else 0.0
                home = self._leg(z, depot, t + add_t)[0]
                if reserve:                                   # traffic may change while unloading
                    home = max(home, self._leg(z, depot, t + add_t + reserve)[0])
                if t + add_t + reserve + home <= self.shift:   # HARD constraint
                    if reload:
                        route.append((depot, 0))
                        load = cap
                    if self.kind == "depot":
                        load -= amt
                    else:
                        load += amt
                        if amt < 0:
                            need_left += amt
                    route.append((z, amt))
                    cur, t, km = z, t + add_t, km + add_km
                    done[i] = abs(amt)
                    k += 1
                elif len(route) == 1:            # does not fit even an empty van: skip it
                    k += 1
                else:
                    break                        # shift is over -> next van
            if self.kind == "pd" and load > 0:   # leftovers are dropped where the van is
                route.append((cur, -load))
            if len(route) > 1:
                km += self._leg(cur, depot, t)[1]
                route.append((depot, 0))
                routes.append(route)
                total_km += km
        return routes, total_km, done

    def unserved(self, done):
        if self.kind == "depot":
            return int((self.qty - done).sum())
        drops = self.qty < 0
        return int(-self.qty[drops].sum() - done[drops].sum())

    def cost(self, perm):
        _, km, done = self.decode(perm)
        return km + PENALTY_KM * self.unserved(done)


class ResumeProblem:
    """Re-planning after a road incident (the van is already on its way).

    The van stands at `zone`, minute t0 of its shift, with `load` scooters on board. Its remaining
    stops are the tasks; a permutation is decoded from the van's CURRENT state with the NEW road
    network (clock without the blocked cells): unreachable stops are dropped, quantities are cut to
    what is on board / what fits, and a stop is skipped if the van could not be back at the depot
    before the end of the shift any more. Same optimizers as for the full problem (GA, greedy...).

        cost(perm) = km + PENALTY_KM * scooters that were meant to be delivered but will not be"""
    kind = "resume"

    def __init__(self, clock, depot, zone, t0, load, cap, shift_min, stops, deploy,
                 stop_min=STOP_MIN, per_scooter_min=PER_SCOOTER_MIN, reload_min=RELOAD_MIN):
        self.clock, self.depot, self.zone, self.t0, self.load0 = clock, depot, zone, t0, load
        self.cap, self.shift, self.stops, self.deploy = cap, shift_min, stops, deploy
        self.stop_min, self.per_min, self.reload_min = stop_min, per_scooter_min, reload_min
        self.n = len(stops)
        self.qty = np.array([len(s["pick"]) if "pick" in s else -int(s.get("drop", 0)) for s in stops], int)
        self.want = int(sum(int(s.get("drop", 0)) for s in stops))
        idx = [int(s["zone"]) for s in stops] + [zone]
        K = clock.tables(t0)[1]
        self.edge = K[np.ix_(idx, idx)]

    def decode(self, perm):
        c = self.clock
        cur, t, km, load, out, delivered = self.zone, self.t0, 0.0, self.load0, [], 0
        for i in perm:
            st = self.stops[i]
            z = int(st["zone"])
            lm, lk = c.minutes(cur, z, t), c.km(cur, z, t)
            if lm >= 1e4:                                   # cut off by the closure
                continue
            if st.get("reload"):
                if not self.deploy or load >= self.cap:
                    continue
                dt, new, k = lm + self.reload_min, {"zone": z, "reload": True}, self.cap - load
            elif "pick" in st:
                k = min(len(st["pick"]), self.cap - load)
                if k <= 0:
                    continue
                dt, new = lm + self.stop_min + self.per_min * k, {"zone": z, "pick": list(st["pick"][:k])}
            else:
                k = min(int(st.get("drop", 0)), load)
                if k <= 0:
                    continue
                dt, new, k = lm + self.stop_min + self.per_min * k, {"zone": z, "drop": k}, -k
            after = load + k
            reserve = 0.0 if self.deploy else self.per_min * after
            home = max(c.minutes(z, self.depot, t + dt), c.minutes(z, self.depot, t + dt + reserve))
            if t + dt + reserve + home > self.shift:        # would not be back in time: skip this stop
                continue
            out.append(new)
            t, km, cur, load = t + dt, km + lk, z, after
            if k < 0:
                delivered += -k
        km += c.km(cur, self.depot, t)
        return out, km, delivered

    def cost(self, perm):
        _, km, delivered = self.decode(perm)
        return km + PENALTY_KM * max(0, self.want - delivered)


def replan_route(prob, rng, exact_up_to=6, iters=1200):
    """Exhaustive search for short remainders (optimal), simulated annealing otherwise (``iters`` steps)."""
    import itertools
    if prob.n == 0:
        return []
    if prob.n <= exact_up_to:
        best = min(itertools.permutations(range(prob.n)), key=prob.cost)
    else:
        best = simulated_annealing(prob, rng, iters=iters)[0]
    return prob.decode(list(best))[0]


# ======================================================================= optimizers
def greedy(prob, rng=None):
    """Nearest neighbour. For pickup & delivery: pick when empty, drop when full."""
    n, E = prob.n, prob.edge
    left, cur, perm, load = set(range(n)), n, [], 0
    while left:
        cand = left
        if prob.kind == "pd":
            picks = {j for j in left if prob.qty[j] > 0}
            drops = left - picks
            if load <= 0 and picks:
                cand = picks
            elif (load >= prob.cap or not picks) and drops:
                cand = drops
        nxt = min(cand, key=lambda j: E[cur, j])
        if prob.kind == "pd":
            load = min(prob.cap, max(0, load + prob.qty[nxt]))
        perm.append(nxt)
        left.remove(nxt)
        cur = nxt
    perm = np.array(perm, int)
    c = prob.cost(perm)
    return perm, c, [c]


def pmx(p1, p2, rng):
    """Partially-mapped crossover (Week 10): the child is always a valid permutation."""
    n = len(p1)
    a, b = sorted(rng.choice(n + 1, 2, replace=False))
    child = -np.ones(n, int)
    child[a:b] = p1[a:b]
    seg = set(p1[a:b].tolist())
    pos2 = np.empty(n, int)
    pos2[p2] = np.arange(n)
    for i in range(a, b):
        g = p2[i]
        if g in seg:
            continue
        j = i
        while a <= j < b:                    # follow the mapping until outside the segment
            j = pos2[p1[j]]
        child[j] = g
    child[child < 0] = p2[child < 0]
    return child


def genetic(prob, rng, pop=40, gens=60, pc=0.9, pm=0.4, k=3, elite=2, trace=None):
    n = prob.n
    P = [greedy(prob)[0]] + [rng.permutation(n) for _ in range(pop - 1)]
    fit = np.array([prob.cost(p) for p in P])
    hist = [fit.min()]

    def tournament():
        c = rng.choice(pop, k, replace=False)
        return P[c[np.argmin(fit[c])]]

    for _ in range(gens):
        order = np.argsort(fit)
        new = [P[i].copy() for i in order[:elite]]               # elitism
        while len(new) < pop:
            p1, p2 = tournament(), tournament()
            c = pmx(p1, p2, rng) if rng.random() < pc else p1.copy()
            if rng.random() < pm:
                i, j = sorted(rng.choice(n, 2, replace=False))
                if rng.random() < 0.5:
                    c[i], c[j] = c[j], c[i]                         # swap mutation
                else:
                    c[i:j + 1] = c[i:j + 1][::-1].copy()            # inversion mutation
            new.append(c)
        P = new
        fit = np.array([prob.cost(p) for p in P])
        hist.append(min(hist[-1], fit.min()))
        if trace is not None:                    # (generation, best, best fitness, mean fitness)
            trace.append((len(hist) - 1, P[int(np.argmin(fit))].copy(), float(fit.min()), float(fit.mean())))
    b = int(np.argmin(fit))
    return P[b], fit[b], hist


def ant_system(prob, rng, ants=15, iters=40, alpha=1.0, beta=3.0, rho=0.3, Q=1.0):
    n, E = prob.n, prob.edge
    eta = 1.0 / (E + 0.05)
    L0 = greedy(prob)[1]
    tau = np.full((n + 1, n + 1), 1.0 / (n * L0))
    best, best_c, hist = None, 1e18, []
    for _ in range(iters):
        tours = []
        for _ in range(ants):
            cur, left, perm = n, np.ones(n, bool), []
            for _ in range(n):
                w = (tau[cur][:n] ** alpha) * (eta[cur][:n] ** beta) * left
                j = rng.choice(n, p=w / w.sum())                    # roulette wheel
                perm.append(j)
                left[j] = False
                cur = j
            perm = np.array(perm)
            tours.append((perm, prob.cost(perm)))
        tau *= (1 - rho)                                            # evaporation
        for perm, c in tours:                                       # deposit Q / L_k
            path = np.concatenate([[n], perm, [n]])
            tau[path[:-1], path[1:]] += Q / c
            if c < best_c:
                best, best_c = perm, c
        hist.append(best_c)
    return best, best_c, hist


def simulated_annealing(prob, rng, iters=2400, T0_frac=0.05, cooling=0.998, trace=None):
    perm, c, _ = greedy(prob)
    best, best_c = perm.copy(), c
    T = T0_frac * c + 1e-9
    hist = [c]
    n = prob.n
    for it in range(iters):
        i, j = sorted(rng.choice(n, 2, replace=False))
        cand = perm.copy()
        move = rng.integers(3)
        if move == 0:
            cand[i:j + 1] = cand[i:j + 1][::-1]                     # 2-opt neighbour
        elif move == 1:
            cand[i], cand[j] = cand[j], cand[i]                     # swap
        else:
            cand = np.insert(np.delete(cand, j), i, perm[j])        # insertion
        cc = prob.cost(cand)
        if cc < c or rng.random() < math.exp(-(cc - c) / T):        # Metropolis rule
            perm, c = cand, cc
            if c < best_c:
                best, best_c = perm.copy(), c
        T *= cooling
        if it % 40 == 0:
            hist.append(best_c)
            if trace is not None:                # (step of 40 iterations, best, best cost, current cost)
                trace.append((it // 40, best.copy(), float(best_c), float(c)))
    return best, best_c, hist


def tabu_search(prob, rng, iters=80, neigh=30, tenure=8):
    perm, c, _ = greedy(prob)
    best, best_c = perm.copy(), c
    tabu, hist, n = {}, [c], prob.n
    for it in range(iters):
        cands = []
        for _ in range(neigh):
            i, j = sorted(rng.choice(n, 2, replace=False))
            cand = perm.copy()
            cand[i], cand[j] = cand[j], cand[i]
            cands.append((prob.cost(cand), cand, (perm[i], perm[j])))
        cands.sort(key=lambda x: x[0])
        for cc, cand, move in cands:
            key = tuple(sorted(move))
            if tabu.get(key, -1) < it or cc < best_c:                # aspiration criterion
                perm, c = cand, cc
                tabu[key] = it + tenure                              # tabu tenure
                break
        if c < best_c:
            best, best_c = perm.copy(), c
        hist.append(best_c)
    return best, best_c, hist


OPTIMIZERS = {"greedy": greedy, "GA+PMX": genetic, "Ant System": ant_system,
              "Sim. Annealing": simulated_annealing, "Tabu": tabu_search}


class Router:
    """Fleet of vans used by the simulator. Each operation has its own fleet / shift."""
    FLEET = {  # operation: (vans, shift minutes)
        "deploy": (5, 240), "collect": (5, 300), "morning": (3, 180),
        "day": (2, 150), "night": (1, 120)}

    def __init__(self, D, depot, cap=30, method="Sim. Annealing", seed=0):
        self.D, self.depot, self.cap = D, depot, cap
        self.method = method
        self.rng = np.random.default_rng(seed)
        self.log = []            # (op, problem) captured for the offline benchmark
        self.last_routes = {}
        self.ctx = None          # (day, hour) set by the simulator, for the demo replay
        self.history = []        # (day, hour, op, routes, km)

    def solve(self, prob, op):
        if prob.n <= 2:
            perm = np.arange(prob.n)
        else:
            perm = OPTIMIZERS[self.method](prob, self.rng)[0]
        if prob.n:
            self.log.append((op, prob))
        routes, km, done = prob.decode(perm)
        self.last_routes[op] = routes
        if self.ctx is not None and routes:
            self.history.append((*self.ctx, op, routes, km))
        return routes, km, done

    def depot_op(self, counts, op):
        """counts[z] scooters to deliver to (op='deploy') / collect from z.
        Returns km and the number actually served per zone."""
        tasks = []
        for z in np.flatnonzero(counts):
            q = int(counts[z])
            while q > 0:
                tasks.append((z, min(q, self.cap)))
                q -= self.cap
        vans, shift = self.FLEET[op]
        prob = VanProblem(self.D, self.depot, tasks, self.cap, vans, shift, "depot")
        _, km, done = self.solve(prob, op)
        served = np.zeros_like(counts)
        for (z, _), d in zip(tasks, done):
            served[z] += d
        return km, served

    def pd_op(self, pick, drop, op):
        """pick[z] / drop[z]: scooters available to take / wanted. Returns km and routes."""
        tasks = [(z, int(pick[z])) for z in np.flatnonzero(pick)] + \
                [(z, -int(drop[z])) for z in np.flatnonzero(drop)]
        vans, shift = self.FLEET[op]
        prob = VanProblem(self.D, self.depot, tasks, self.cap, vans, shift, "pd")
        routes, km, _ = self.solve(prob, op)
        return km, routes
