"""Our solver for the shared benchmark v2 (``benchmarks_v2``).

Course algorithms used:

- **Uniform-Cost Search** (Dijkstra) on the road graph gives the path with the fewest kilometres
  (ties broken by minutes) for every network state: before the first closure, after it, and so on.
- **Nearest-neighbour construction** builds a first plan for all vans.
- **Simulated annealing** improves the stop sequences of all vans together.

A plan is one list of stations per van. The decoder turns it into quantities:
- at a station with a surplus the van picks up as much as it can still deliver later in its list;
- at a station with a deficit it drops what it can.

A visit that would move nothing is skipped, so the search can add and remove visits freely.
Every leg is driven on real road edges. The decoder knows when each closure happens and never
enters an edge after it has been closed. This is the static mode: the closures are known from the
input file.

``solve_dynamic`` is the dynamic mode, where the solver is not shown any future closure. The plan is
executed until a closure happens. At that moment every van still on the road reports where it is,
and the remaining work is planned again with the new network.
"""

import heapq
import math
import random
import time
from collections import defaultdict

EPS = 1e-6
PEN = 1000.0          # one scooter left in the wrong place costs as much as 1000 km
CAP = 10


class Network:
    """Road paths for each closure state. State k = base closures + the first k events."""

    def __init__(self, case, events, base_closed=()):
        self.period = case["period"]
        self.edges = {e["id"]: e for e in case["edges"]}
        self.out = defaultdict(list)
        for e in case["edges"]:
            self.out[e["from"]].append(e)
        self.events = sorted(events, key=lambda ev: ev["at_minute"])
        self.at = [ev["at_minute"] for ev in self.events]
        closed = set(base_closed)
        self.closed = [frozenset(closed)]
        for ev in self.events:
            closed |= set(ev["edge_ids"])
            self.closed.append(frozenset(closed))
        self.ev_sets = [frozenset(ev["edge_ids"]) for ev in self.events]
        # A* heuristic: straight-line km (no road is shorter than the straight line between its ends).
        # Without coordinates the heuristic is 0 and A* is Uniform-Cost Search.
        self.xy = ({n["id"]: (n["x_km"], n["y_km"]) for n in case["nodes"]}
                   if case.get("nodes") and all("x_km" in n for n in case["nodes"]) else None)
        self._trees = {}
        self._legs = {}

    def h(self, a, b):
        if self.xy is None:
            return 0.0
        (x1, y1), (x2, y2) = self.xy[a], self.xy[b]
        return math.hypot(x1 - x2, y1 - y2) * (1 - 1e-6)

    def astar(self, state, a, b):
        """A*: the path with the fewest km (ties: fewest minutes) avoiding the closures of ``state``."""
        closed = self.closed[state]
        best = {a: (0.0, 0.0)}
        parent = {}
        queue = [(self.h(a, b), 0.0, 0.0, a)]
        while queue:
            _, km, mins, node = heapq.heappop(queue)
            if (km, mins) != best[node]:
                continue
            if node == b:
                edges = []
                while node != a:
                    e = parent[node]
                    edges.append(e)
                    node = e["from"]
                return km, mins, edges[::-1]
            for e in self.out[node]:
                if e["id"] in closed:
                    continue
                cost = (km + e["distance_km"], mins + self.minutes(e))
                if cost < best.get(e["to"], (math.inf, math.inf)):
                    best[e["to"]] = cost
                    parent[e["to"]] = e
                    heapq.heappush(queue, (cost[0] + self.h(e["to"], b), cost[0], cost[1], e["to"]))
        return None

    def minutes(self, edge):
        return edge["travel_minutes"][self.period]

    def _tree(self, state, source):
        """Uniform-cost search from ``source``: cost = (km, minutes), lexicographic."""
        key = (state, source)
        if key in self._trees:
            return self._trees[key]
        closed = self.closed[state]
        best = {source: (0.0, 0.0)}
        parent = {}
        queue = [(0.0, 0.0, source)]
        while queue:
            km, mins, node = heapq.heappop(queue)
            if (km, mins) != best[node]:
                continue
            for e in self.out[node]:
                if e["id"] in closed:
                    continue
                cost = (km + e["distance_km"], mins + self.minutes(e))
                if cost < best.get(e["to"], (math.inf, math.inf)):
                    best[e["to"]] = cost
                    parent[e["to"]] = e
                    heapq.heappush(queue, (*cost, e["to"]))
        self._trees[key] = (best, parent)
        return best, parent

    def _path(self, state, a, b):
        """(km, minutes, edges, entry offsets of edges closed by each later event)."""
        key = (state, a, b)
        if key in self._legs:
            return self._legs[key]
        found = self.astar(state, a, b)
        if found is None:
            self._legs[key] = None
            return None
        km_ab, min_ab, edges = found
        first = [math.inf] * len(self.events)
        t = 0.0
        for e in edges:
            for k in range(state, len(self.events)):
                if e["id"] in self.ev_sets[k] and first[k] == math.inf:
                    first[k] = t
            t += self.minutes(e)
        out = (km_ab, min_ab, [e["id"] for e in edges], first)
        self._legs[key] = out
        return out

    def leg(self, a, b, t):
        """Shortest valid path from a to b leaving at minute t: (km, minutes, edge ids) or None."""
        if a == b:
            return 0.0, 0.0, []
        state = sum(1 for x in self.at if x <= t + EPS)
        while True:
            p = self._path(state, a, b)
            if p is None:
                return None
            km, mins, edges, first = p
            bad = None
            for k in range(state, len(self.events)):
                # only a closed road that is really on the path and entered after the closure counts
                if first[k] != math.inf and t + first[k] + EPS >= self.at[k]:
                    bad = k
                    break
            if bad is None:
                return km, mins, edges
            state = bad + 1          # avoid that closure altogether


class Problem:
    """Stations with a surplus (>0) or a deficit (<0), vans with a start, a time and a load."""

    def __init__(self, case, net, vans, balance, deadline, w_time=0.1):
        self.case, self.net = case, net
        self.node = {s["id"]: s["node_id"] for s in case["stations"]}
        self.vans = vans                      # [{"id", "node", "t", "load"}]
        self.balance = dict(balance)          # station -> available - target (only non-zero)
        self.stations = sorted(self.balance)
        self.deadline = deadline
        self.w_time = w_time

    def decode(self, plan, detail=False):
        """plan: list of station lists per van -> (cost, metrics, stops per van)."""
        rem = dict(self.balance)
        km_total, makespan, late, leftover = 0.0, 0.0, 0.0, 0
        stops_all = []
        for van, seq in zip(self.vans, plan):
            pos, t, load = van["node"], van["t"], van["load"]
            stops = []
            for i, sid in enumerate(seq):
                r = rem.get(sid, 0)
                if r > 0 and load < CAP:
                    need = 0
                    seen = set()
                    for nxt in seq[i + 1:]:
                        if nxt not in seen and rem.get(nxt, 0) < 0:
                            seen.add(nxt)
                            need -= rem[nxt]
                    q = min(CAP - load, r, need - load)
                    if q <= 0:
                        continue
                    kind = "pickup"
                elif r < 0 and load > 0:
                    q = min(load, -r)
                    kind = "drop"
                else:
                    continue
                leg = self.net.leg(pos, self.node[sid], t)
                if leg is None:
                    continue
                km, mins, edges = leg
                km_total += km
                t += mins
                pos = self.node[sid]
                if kind == "pickup":
                    load += q
                    rem[sid] = r - q
                else:
                    load -= q
                    rem[sid] = r + q
                if detail:
                    stops.append({"station_id": sid, kind: q, "edge_ids": edges, "arrive": t})
            leftover += load
            late += max(0.0, t - self.deadline)
            makespan = max(makespan, t)
            stops_all.append(stops)
        unmet = sum(-r for r in rem.values() if r < 0)
        cost = km_total + self.w_time * makespan + PEN * (unmet + leftover + late)
        return cost, {"km": km_total, "makespan": makespan, "unmet": unmet, "leftover": leftover,
                      "late": late}, stops_all

    # ---------- construction ----------
    def nearest_neighbour(self):
        """Vans take turns (earliest first) and go to the nearest station where they are useful."""
        rem = dict(self.balance)
        state = [[v["node"], v["t"], v["load"]] for v in self.vans]
        plan = [[] for _ in self.vans]
        guard = 0
        while any(r < 0 for r in rem.values()) and guard < 10000:
            guard += 1
            k = min(range(len(state)), key=lambda j: state[j][1])
            pos, t, load = state[k]
            best = None
            for sid, r in rem.items():
                if r > 0 and load < CAP:
                    q = min(CAP - load, r)
                elif r < 0 and load > 0:
                    q = min(load, -r)
                else:
                    continue
                leg = self.net.leg(pos, self.node[sid], t)
                if leg is None:
                    continue
                score = (leg[0] + 0.01) / q
                if best is None or score < best[0]:
                    best = (score, sid, q, leg)
            if best is None:
                state[k][1] = math.inf           # this van has nothing useful to do
                if all(s[1] == math.inf for s in state):
                    break
                continue
            _, sid, q, leg = best
            plan[k].append(sid)
            if rem[sid] > 0:
                rem[sid] -= q
                state[k][2] += q
            else:
                rem[sid] += q
                state[k][2] -= q
            state[k][0], state[k][1] = self.node[sid], t + leg[1]
        return plan

    # ---------- search moves (shared by simulated annealing and the GA mutation) ----------
    def neighbour(self, plan, rng):
        """One random change of the plan, or None if the move does not apply."""
        new = [list(s) for s in plan]
        nv = len(new)
        move = rng.random()
        a = rng.randrange(nv)
        if move < 0.25 and new[a]:                         # relocate a visit (maybe to another van)
            x = new[a].pop(rng.randrange(len(new[a])))
            b = rng.randrange(nv)
            new[b].insert(rng.randrange(len(new[b]) + 1), x)
        elif move < 0.42 and new[a]:                       # move a segment of 2-4 visits (keeps pick -> drop together)
            n = rng.randint(2, 4)
            i = rng.randrange(len(new[a]))
            seg = new[a][i:i + n]
            del new[a][i:i + n]
            b = rng.randrange(nv)
            j = rng.randrange(len(new[b]) + 1)
            new[b][j:j] = seg[::-1] if rng.random() < 0.2 else seg
        elif move < 0.50:                                  # swap two visits
            b = rng.randrange(nv)
            if not new[a] or not new[b]:
                return None
            i, j = rng.randrange(len(new[a])), rng.randrange(len(new[b]))
            new[a][i], new[b][j] = new[b][j], new[a][i]
        elif move < 0.62 and len(new[a]) > 2:              # 2-opt: reverse a segment
            i, j = sorted(rng.sample(range(len(new[a])), 2))
            new[a][i:j + 1] = new[a][i:j + 1][::-1]
        elif move < 0.75 and self.stations:                # add a visit (lets a station be split)
            new[a].insert(rng.randrange(len(new[a]) + 1), rng.choice(self.stations))
        elif move < 0.87 and new[a]:                       # remove a visit
            new[a].pop(rng.randrange(len(new[a])))
        elif move < 0.95 and nv > 1:                       # swap segments of two vans
            b = rng.randrange(nv)
            if a == b or not new[a] or not new[b]:
                return None
            i, j = rng.randrange(len(new[a])), rng.randrange(len(new[b]))
            n, k = rng.randint(1, 4), rng.randint(1, 4)
            new[a][i:i + n], new[b][j:j + k] = new[b][j:j + k], new[a][i:i + n]
        elif nv > 1:                                       # exchange the tails of two vans
            b = rng.randrange(nv)
            if a == b:
                return None
            i, j = rng.randrange(len(new[a]) + 1), rng.randrange(len(new[b]) + 1)
            new[a], new[b] = new[a][:i] + new[b][j:], new[b][:j] + new[a][i:]
        else:
            return None
        return new

    # ---------- simulated annealing ----------
    def anneal(self, plan, rng, iters, t0=2.0, t1=0.01, time_limit=None):
        """Geometric cooling over ``iters`` steps, or over ``time_limit`` seconds when it is given."""
        cur = [list(s) for s in plan]
        cur_cost = self.decode(cur)[0]
        best, best_cost = [list(s) for s in cur], cur_cost
        start = time.perf_counter()
        it = 0
        while True:
            if time_limit is not None:
                frac = (time.perf_counter() - start) / time_limit
                if frac >= 1:
                    break
            else:
                if it >= iters:
                    break
                frac = it / max(1, iters - 1)
            it += 1
            temp = t0 * (t1 / t0) ** frac
            new = self.neighbour(cur, rng)
            if new is None:
                continue
            cost = self.decode(new)[0]
            if cost <= cur_cost or rng.random() < math.exp((cur_cost - cost) / temp):
                cur, cur_cost = new, cost
                if cost < best_cost - 1e-12:
                    best, best_cost = [list(s) for s in new], cost
        self.last_stats = {"algorithm": "simulated annealing", "iterations": it}
        return self.clean(best), best_cost

    # ---------- genetic algorithm ----------
    def genetic(self, rng, pop_size=30, generations=200, time_limit=None, seeds=()):
        """GA over plans: tournament selection, van-wise uniform crossover with repair, mutation by
        the search moves, elitism. Stops after ``generations`` or ``time_limit`` seconds."""
        start = time.perf_counter()
        base = self.nearest_neighbour()
        population = [base] + [[list(v) for v in s] for s in seeds if s is not None]
        while len(population) < pop_size:
            child = [list(v) for v in base]
            for _ in range(rng.randint(1, 8)):
                child = self.neighbour(child, rng) or child
            population.append(child)
        scored = sorted(((self.decode(p)[0], p) for p in population), key=lambda x: x[0])
        gen = 0
        while gen < generations and (time_limit is None or time.perf_counter() - start < time_limit):
            gen += 1
            nxt = scored[:2]                                    # elitism: the 2 best survive

            def pick():
                return min(rng.sample(scored, min(3, len(scored))), key=lambda x: x[0])[1]

            while len(nxt) < pop_size:
                pa, pb = pick(), pick()
                child = [list(pa[k] if rng.random() < 0.5 else pb[k]) for k in range(len(pa))]
                child = self.repair(child, rng)
                if rng.random() < 0.8:
                    for _ in range(rng.randint(1, 3)):
                        child = self.neighbour(child, rng) or child
                nxt.append((self.decode(child)[0], child))
            scored = sorted(nxt, key=lambda x: x[0])
        self.last_stats = {"algorithm": "genetic algorithm", "generations": gen, "population": pop_size}
        return self.clean(scored[0][1]), scored[0][0]

    def repair(self, plan, rng):
        """After crossover some stations may be served twice and others not at all: the decoder
        skips useless visits; missing ones are inserted where they add the fewest km."""
        _, m, stops = self.decode(plan, detail=True)
        if not m["unmet"] and not m["leftover"]:
            return plan
        rem = dict(self.balance)
        for van in stops:
            for s in van:
                rem[s["station_id"]] += s.get("drop", 0) - s.get("pickup", 0)
        missing = [sid for sid, r in rem.items() if r != 0]
        rng.shuffle(missing)
        for sid in missing:
            best = None
            for _ in range(6):                                  # a few random positions, keep the cheapest
                k = rng.randrange(len(plan))
                i = rng.randrange(len(plan[k]) + 1)
                cand = [list(v) for v in plan]
                cand[k].insert(i, sid)
                c = self.decode(cand)[0]
                if best is None or c < best[0]:
                    best = (c, cand)
            plan = best[1]
        return plan

    def clean(self, plan):
        """Drop the visits the decoder skips."""
        stops = self.decode(plan, detail=True)[2]
        return [[s["station_id"] for s in van] for van in stops]

    def solve(self, rng, iters=None, restarts=2, seed_plans=(), planner="sa", time_limit=None):
        """planner "sa": simulated annealing (the benchmark default); "ga": genetic algorithm.
        ``time_limit`` (seconds) replaces the iteration budget, e.g. for live re-planning."""
        if not self.stations and not any(v["load"] for v in self.vans):
            self.last_stats = {"algorithm": "nothing to move"}
            return [[] for _ in self.vans]
        if planner == "ga":
            gens = 10 ** 9 if time_limit else 60 + 4 * len(self.stations)
            plan, _ = self.genetic(rng, generations=gens, time_limit=time_limit,
                                   seeds=[p for p in seed_plans if p is not None])
            return plan
        if iters is None:
            iters = 3000 + 400 * len(self.stations)
        starts = [self.nearest_neighbour()] + [p for p in seed_plans if p is not None]
        best, best_cost = None, math.inf
        for r in range(restarts):
            plan, cost = self.anneal(starts[r % len(starts)], rng, iters,
                                     time_limit=time_limit / restarts if time_limit else None)
            if cost < best_cost:
                best, best_cost = plan, cost
        return best


def balances(case):
    return {s["id"]: s["available"] - s["target"] for s in case["stations"]
            if s["available"] != s["target"]}


def to_solution(case, stops_per_van, prefix=None):
    """Stops with explicit edge_ids, in the format of benchmark.py."""
    routes = []
    for truck, stops in zip(case["trucks"], stops_per_van):
        if stops:
            routes.append({"truck_id": truck["id"], "stops": [
                {k: v for k, v in s.items() if k != "arrive"} for s in stops]})
    return {"routes": routes}


def solve_static(case, seed=0, w_time=0.1, iters=None):
    """Closures are known from the input file (the static table)."""
    net = Network(case, case["events"])
    vans = [{"id": t["id"], "node": t["start_node_id"], "t": 0.0, "load": t["initial_load"]}
            for t in case["trucks"]]
    prob = Problem(case, net, vans, balances(case), case["deadline_minutes"], w_time)
    plan = prob.solve(random.Random(seed), iters=iters)
    return to_solution(case, prob.decode(plan, detail=True)[2]), {"plan": plan}


class DynamicRun:
    """Vans drive the current plan; road closures are announced while they drive.

    ``announce(edge_ids, minute)``: everything entered before ``minute`` is driven (a van on an
    edge finishes it), the closure becomes known, and the rest of the work of the vans still on the
    road is planned again (A* paths, SA or GA order of stops). ``timeline()`` gives the driven part
    plus the current plan in the shape of the official evaluator's routes (traversals, visits), so
    a visualizer can draw it at any moment. ``reroutes`` is the re-planning log in the format of the
    shared visualizer (vizualizator.html, section 6.1).
    """

    def __init__(self, case, seed=0, w_time=0.1, iters=None, replan=True, planner="sa", time_limit=None,
                 first_time_limit=None):
        self.case = case
        self.rng = random.Random(seed)
        self.w_time, self.iters, self.replan = w_time, iters, replan
        self.planner, self.time_limit = planner, time_limit
        self.deadline = case["deadline_minutes"]
        self.stock = balances(case)
        self.vans = [{"id": t["id"], "node": t["start_node_id"], "t": 0.0, "load": t["initial_load"],
                      "done": [], "pending": [], "trav": [], "visits": []} for t in case["trucks"]]
        self.known = set()
        self.closures = []
        self.log = []
        self.reroutes = []
        self.active = list(self.vans)
        self.prob, self.plan = self._plan_for(self.active, time_limit=first_time_limit or time_limit)

    def _plan_for(self, active, hint=None, time_limit=None):
        net = Network(self.case, [], base_closed=self.known)
        prob = Problem(self.case, net, [{"id": v["id"], "node": v["node"], "t": v["t"], "load": v["load"]}
                                        for v in active], {k: r for k, r in self.stock.items() if r},
                       self.deadline, self.w_time)
        start = time.perf_counter()
        if hint is not None and not self.replan:
            plan = hint
            prob.last_stats = {"algorithm": "same order of stops, new A* paths"}
        else:
            plan = prob.solve(self.rng, iters=self.iters, seed_plans=[hint] if hint else (),
                              planner=self.planner, time_limit=time_limit)
        self.compute_s = time.perf_counter() - start
        self.stats = dict(getattr(prob, "last_stats", {}), seconds=round(self.compute_s, 3))
        return prob, plan

    def _planned(self):
        """Stops of the current plan per active van (absolute arrival minutes)."""
        return self.prob.decode(self.plan, detail=True)[2]

    def _advance(self, m):
        """Drive the current plan up to minute m. Returns [(van, stations still to visit)]."""
        kept = []
        for v, stops in zip(self.active, self._planned()):
            left = []
            for idx, s in enumerate(stops):
                reached = True
                for eid in s["edge_ids"]:                # edges entered before the closure are driven
                    if v["t"] >= m - EPS:
                        reached = False
                        break
                    e = self.prob.net.edges[eid]
                    dep = v["t"]
                    v["t"] = dep + self.prob.net.minutes(e)
                    v["pending"].append(eid)
                    v["trav"].append({"edge_id": eid, "depart_minute": dep, "arrive_minute": v["t"]})
                    v["node"] = e["to"]
                if not reached or v["t"] >= m - EPS:     # not there before the news: plan it again
                    left = [x["station_id"] for x in stops[idx:]]
                    break
                pick, drop = s.get("pickup", 0), s.get("drop", 0)
                self.stock[s["station_id"]] = self.stock.get(s["station_id"], 0) - pick + drop
                v["load"] += pick - drop
                v["done"].append({"station_id": s["station_id"],
                                  **({"pickup": pick} if "pickup" in s else {"drop": drop}),
                                  "edge_ids": v["pending"]})
                v["visits"].append({"station_id": s["station_id"], "at_minute": v["t"], "pickup": pick,
                                    "drop": drop, "load_after": v["load"], "edges_traversed": len(v["trav"])})
                v["pending"] = []
            if left or v["load"] > 0 or v["pending"]:
                kept.append((v, left))
        return kept

    def _future_legs(self):
        """{van id: [(station id, [edge ids of the leg])]} of the current plan."""
        return {v["id"]: [(s["station_id"], list(s["edge_ids"])) for s in stops]
                for v, stops in zip(self.active, self._planned())}

    def announce(self, edge_ids, m):
        """A road closes at minute m (both directions should be listed). Re-plans the vans on the road."""
        before = self._future_legs()
        driven_before = {v["id"]: len(v["trav"]) for v in self.vans}
        visits_before = {v["id"]: len(v["visits"]) for v in self.vans}
        kept = self._advance(m)
        closed = set(edge_ids)
        self.known |= closed
        self.closures.append({"at_minute": m, "edge_ids": list(edge_ids)})
        self.active = [v for v, _ in kept]
        if not self.active:
            self.stats = {"algorithm": "no van on the road", "seconds": 0.0}
            return []
        self.prob, self.plan = self._plan_for(self.active, [left for _, left in kept], self.time_limit)
        after = self._future_legs()
        new_entries = []
        for v in self.active:
            old_legs = before.get(v["id"], [])
            # what was still ahead of the van when the news came: the not-yet-driven rest of the old plan
            driven_now = len(v["trav"]) - driven_before[v["id"]]
            old_rest = [eid for _, leg in old_legs for eid in leg][driven_now:]
            hit = sorted(closed.intersection(old_rest))
            stops_now = len(v["visits"]) - visits_before[v["id"]]
            old_order = [sid for sid, _ in old_legs][stops_now:]
            new_legs = after.get(v["id"], [])
            new_first = new_legs[0][1] if new_legs else []
            if hit or old_order != [sid for sid, _ in new_legs]:
                new_entries.append({"at_minute": m, "truck_id": v["id"], "node_id": v["node"],
                                    "station_id": new_legs[0][0] if new_legs else None,
                                    "closed_edge_ids": hit, "old_edge_ids": old_rest[:12],
                                    "new_edge_ids": new_first})
        self.reroutes.extend(new_entries)
        self.log.append({"at_minute": m, "vans_on_road": len(self.active), **self.stats})
        return new_entries

    def timeline(self):
        """Driven part + current plan per van, shaped like the official evaluator's routes."""
        plan_by_id = {v["id"]: stops for v, stops in zip(self.active, self._planned())}
        out = []
        for v in self.vans:
            trav, visits = list(v["trav"]), list(v["visits"])
            t, load = v["t"], v["load"]
            for s in plan_by_id.get(v["id"], []):
                for eid in s["edge_ids"]:
                    e = self.prob.net.edges[eid]
                    trav.append({"edge_id": eid, "depart_minute": t, "arrive_minute": t + self.prob.net.minutes(e)})
                    t += self.prob.net.minutes(e)
                pick, drop = s.get("pickup", 0), s.get("drop", 0)
                load += pick - drop
                visits.append({"station_id": s["station_id"], "at_minute": t, "pickup": pick, "drop": drop,
                               "load_after": load, "edges_traversed": len(trav), "planned": True})
            km = sum(self.prob.net.edges[x["edge_id"]]["distance_km"] for x in trav)
            out.append({"truck_id": v["id"], "traversals": trav, "visits": visits, "minutes": t,
                        "distance_km": km, "load": load, "node": v["node"]})
        return out

    def _park(self, v):
        """A van stopped between stations with nothing left to do: the nearest station to end at."""
        net = Network(self.case, [], base_closed=self.known)
        node_of = {s["id"]: s["node_id"] for s in self.case["stations"]}
        best = min(((net.leg(v["node"], n, v["t"]), sid) for sid, n in node_of.items()),
                   key=lambda x: x[0][0] if x[0] else math.inf)
        (km, mins, edges), sid = best
        return {"station_id": sid, "edge_ids": list(v["pending"]) + edges}, net, edges

    def current_solution(self):
        """What has been driven plus the current plan, as a benchmark solution with explicit edge_ids.

        Any evaluator replays it with the closures announced so far: this is the live state."""
        plan_by_id = {v["id"]: stops for v, stops in zip(self.active, self._planned())}
        per_van = []
        for v in self.vans:
            stops = [dict(s, edge_ids=list(s["edge_ids"])) for s in v["done"]]
            planned = plan_by_id.get(v["id"], [])
            for i, s in enumerate(planned):
                stops.append({"station_id": s["station_id"],
                              **({"pickup": s["pickup"]} if "pickup" in s else {"drop": s["drop"]}),
                              "edge_ids": (list(v["pending"]) if i == 0 else []) + list(s["edge_ids"])})
            if not planned and v["pending"]:
                stops.append(self._park(v)[0])
            per_van.append(stops)
        return to_solution(self.case, per_van)

    def finish(self):
        """Drive the rest of the plan and return the full solution with explicit edge_ids."""
        self._advance(math.inf)
        self.active = []
        for v in self.vans:                              # a van stopped between stations
            if v["pending"]:
                net = Network(self.case, [], base_closed=self.known)
                node_of = {s["id"]: s["node_id"] for s in self.case["stations"]}
                best = min(((net.leg(v["node"], n, v["t"]), sid) for sid, n in node_of.items()),
                           key=lambda x: x[0][0] if x[0] else math.inf)
                (km, mins, edges), sid = best
                for eid in edges:
                    e = net.edges[eid]
                    v["trav"].append({"edge_id": eid, "depart_minute": v["t"], "arrive_minute": v["t"] + net.minutes(e)})
                    v["t"] += net.minutes(e)
                v["done"].append({"station_id": sid, "edge_ids": v["pending"] + edges})
                v["pending"] = []
        return to_solution(self.case, [v["done"] for v in self.vans])


def solve_dynamic(case, seed=0, w_time=0.1, iters=None, replan=True, planner="sa", time_limit=None):
    """The solver is not shown future closures. Each closure is announced when it happens.

    The vans still driving report where they are, and the rest of the work is planned again
    (``replan=False``: they keep their stop order, and only the road paths change).
    """
    run = DynamicRun(case, seed=seed, w_time=w_time, iters=iters, replan=replan, planner=planner,
                     time_limit=time_limit)
    for ev in sorted(case["events"], key=lambda e: e["at_minute"]):
        if not run.active:
            break
        run.announce(ev["edge_ids"], ev["at_minute"])
    return run.finish(), {"replans": run.log, "reroutes": run.reroutes}


def lower_bound_km(case):
    """Van km cannot be below (scooter-km of the cheapest transport plan) / capacity.

    A van carries at most 10 scooters, so every van-km moves at most 10 scooter-km. The transport
    plan (min-cost flow from surplus to deficit on road km without closures) gives the fewest
    scooter-km. Closures only make roads longer, so the bound stays valid.
    """
    net = Network(case, [])
    node = {s["id"]: s["node_id"] for s in case["stations"]}
    bal = balances(case)
    sup = {k: v for k, v in bal.items() if v > 0}
    dem = {k: -v for k, v in bal.items() if v < 0}
    d = {(a, b): net.leg(node[a], node[b], 0)[0] for a in sup for b in dem}
    # successive shortest paths on the bipartite transport network (unit = one scooter)
    flow = defaultdict(int)
    total = 0.0
    while sum(dem.values()) > 0:
        # Bellman-Ford over residual: source -> supply -> demand (forward d, backward -d if flow) -> sink
        dist = {("s", a): 0.0 for a in sup if sup[a] > 0}
        prev = {}
        for _ in range(len(sup) + len(dem) + 2):
            changed = False
            for (a, b), c in d.items():
                if ("s", a) in dist and dist[("s", a)] + c < dist.get(("t", b), math.inf) - 1e-12:
                    dist[("t", b)] = dist[("s", a)] + c
                    prev[("t", b)] = ("s", a)
                    changed = True
                if flow[(a, b)] > 0 and ("t", b) in dist and dist[("t", b)] - c < dist.get(("s", a), math.inf) - 1e-12:
                    dist[("s", a)] = dist[("t", b)] - c
                    prev[("s", a)] = ("t", b)
                    changed = True
            if not changed:
                break
        b = min((x for x in dem if dem[x] > 0 and ("t", x) in dist), key=lambda x: dist[("t", x)])
        path, cur = [], ("t", b)
        while cur in prev:
            path.append((prev[cur], cur))
            cur = prev[cur]
        a0 = cur[1]
        amt = min(sup[a0], dem[b])
        for u, v in path:
            if u[0] == "s":
                amt = min(amt, 10 ** 9)
            else:
                amt = min(amt, flow[(v[1], u[1])])
        for u, v in path:
            if u[0] == "s":
                flow[(u[1], v[1])] += amt
            else:
                flow[(v[1], u[1])] -= amt
        sup[a0] -= amt
        dem[b] -= amt
        total += amt * dist[("t", b)]
    return total / CAP
