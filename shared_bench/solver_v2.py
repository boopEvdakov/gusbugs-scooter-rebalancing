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
        self._trees = {}
        self._legs = {}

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
        best, parent = self._tree(state, a)
        if b not in best:
            self._legs[key] = None
            return None
        edges, node = [], b
        while node != a:
            e = parent[node]
            edges.append(e)
            node = e["from"]
        edges.reverse()
        first = [math.inf] * len(self.events)
        t = 0.0
        for e in edges:
            for k in range(state, len(self.events)):
                if e["id"] in self.ev_sets[k] and first[k] == math.inf:
                    first[k] = t
            t += self.minutes(e)
        out = (best[b][0], best[b][1], [e["id"] for e in edges], first)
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

    # ---------- simulated annealing ----------
    def anneal(self, plan, rng, iters, t0=2.0, t1=0.01):
        cur = [list(s) for s in plan]
        cur_cost = self.decode(cur)[0]
        best, best_cost = [list(s) for s in cur], cur_cost
        nv = len(cur)
        for it in range(iters):
            temp = t0 * (t1 / t0) ** (it / max(1, iters - 1))
            new = [list(s) for s in cur]
            move = rng.random()
            a = rng.randrange(nv)
            if move < 0.25 and new[a]:                     # relocate a visit (maybe to another van)
                x = new[a].pop(rng.randrange(len(new[a])))
                b = rng.randrange(nv)
                new[b].insert(rng.randrange(len(new[b]) + 1), x)
            elif move < 0.42 and new[a]:                   # move a segment of 2-4 visits (keeps pick -> drop together)
                n = rng.randint(2, 4)
                i = rng.randrange(len(new[a]))
                seg = new[a][i:i + n]
                del new[a][i:i + n]
                b = rng.randrange(nv)
                j = rng.randrange(len(new[b]) + 1)
                new[b][j:j] = seg[::-1] if rng.random() < 0.2 else seg
            elif move < 0.50:                              # swap two visits
                b = rng.randrange(nv)
                if not new[a] or not new[b]:
                    continue
                i, j = rng.randrange(len(new[a])), rng.randrange(len(new[b]))
                new[a][i], new[b][j] = new[b][j], new[a][i]
            elif move < 0.62 and len(new[a]) > 2:          # 2-opt: reverse a segment
                i, j = sorted(rng.sample(range(len(new[a])), 2))
                new[a][i:j + 1] = new[a][i:j + 1][::-1]
            elif move < 0.75 and self.stations:            # add a visit (lets a station be split)
                new[a].insert(rng.randrange(len(new[a]) + 1), rng.choice(self.stations))
            elif move < 0.87 and new[a]:                   # remove a visit
                new[a].pop(rng.randrange(len(new[a])))
            elif move < 0.95 and nv > 1:                   # swap segments of two vans
                b = rng.randrange(nv)
                if a == b or not new[a] or not new[b]:
                    continue
                i, j = rng.randrange(len(new[a])), rng.randrange(len(new[b]))
                n, k = rng.randint(1, 4), rng.randint(1, 4)
                new[a][i:i + n], new[b][j:j + k] = new[b][j:j + k], new[a][i:i + n]
            elif nv > 1:                                   # exchange the tails of two vans
                b = rng.randrange(nv)
                if a == b:
                    continue
                i, j = rng.randrange(len(new[a]) + 1), rng.randrange(len(new[b]) + 1)
                new[a], new[b] = new[a][:i] + new[b][j:], new[b][:j] + new[a][i:]
            else:
                continue
            cost = self.decode(new)[0]
            if cost <= cur_cost or rng.random() < math.exp((cur_cost - cost) / temp):
                cur, cur_cost = new, cost
                if cost < best_cost - 1e-12:
                    best, best_cost = [list(s) for s in new], cost
        return self.clean(best), best_cost

    def clean(self, plan):
        """Drop the visits the decoder skips."""
        stops = self.decode(plan, detail=True)[2]
        return [[s["station_id"] for s in van] for van in stops]

    def solve(self, rng, iters=None, restarts=2, seed_plans=()):
        if not self.stations and not any(v["load"] for v in self.vans):
            return [[] for _ in self.vans]           # nothing to move
        if iters is None:
            iters = 3000 + 400 * len(self.stations)
        starts = [self.nearest_neighbour()] + [p for p in seed_plans if p is not None]
        best, best_cost = None, math.inf
        for r in range(restarts):
            plan, cost = self.anneal(starts[r % len(starts)], rng, iters)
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


def solve_dynamic(case, seed=0, w_time=0.1, iters=None, replan=True):
    """The solver is not shown future closures. Each closure is announced when it happens.

    The vans still driving report where they are, and the rest of the work is planned again
    (``replan=False``: they keep their stop order, and only the road paths change).
    """
    rng = random.Random(seed)
    events = sorted(case["events"], key=lambda ev: ev["at_minute"])
    deadline = case["deadline_minutes"]
    stock = balances(case)
    vans = [{"id": t["id"], "node": t["start_node_id"], "t": 0.0, "load": t["initial_load"],
             "done": [], "pending": [], "active": True} for t in case["trucks"]]
    known = set()
    log = []

    def plan_for(active, plan_hint=None):
        net = Network(case, [], base_closed=known)
        prob = Problem(case, net, [{"id": v["id"], "node": v["node"], "t": v["t"], "load": v["load"]}
                                   for v in active], {k: r for k, r in stock.items() if r}, deadline, w_time)
        if plan_hint is not None and not replan:
            plan = plan_hint
        else:
            plan = prob.solve(rng, iters=iters, seed_plans=[plan_hint] if plan_hint else ())
        return prob, plan

    active = vans
    prob, plan = plan_for(active)
    for ev in events + [None]:
        m = ev["at_minute"] if ev else math.inf
        stops_now = prob.decode(plan, detail=True)[2]
        kept = []
        for v, stops in zip(active, stops_now):
            left = []
            for idx, s in enumerate(stops):
                t = v["t"]
                reached = True
                for eid in s["edge_ids"]:            # edges entered before the closure are driven
                    if t >= m - EPS:
                        reached = False
                        break
                    e = prob.net.edges[eid]
                    v["pending"].append(eid)
                    v["node"] = e["to"]
                    t += prob.net.minutes(e)
                    v["t"] = t
                if not reached or v["t"] >= m - EPS:  # not there before the news: plan it again
                    left = [x["station_id"] for x in stops[idx:]]
                    break
                q = s.get("pickup", 0) - s.get("drop", 0)
                stock[s["station_id"]] = stock.get(s["station_id"], 0) - q
                v["load"] += q
                v["done"].append({"station_id": s["station_id"],
                                  **({"pickup": s["pickup"]} if "pickup" in s else {"drop": s["drop"]}),
                                  "edge_ids": v["pending"]})
                v["pending"] = []
            if left or v["load"] > 0 or v["pending"]:
                kept.append((v, left))
        if ev is None:
            break
        known |= set(ev["edge_ids"])
        active = [v for v, _ in kept]
        if not active:
            break
        prob, plan = plan_for(active, [left for _, left in kept])
        log.append({"at_minute": m, "vans_on_road": len(active)})
    # a van stopped between stations: finish its last edge at the nearest station, moving nothing
    for v in vans:
        if v["pending"]:
            net = Network(case, [], base_closed=known)
            node_of = {s["id"]: s["node_id"] for s in case["stations"]}
            best = min(((net.leg(v["node"], n, v["t"]), sid) for sid, n in node_of.items()),
                       key=lambda x: x[0][0] if x[0] else math.inf)
            (km, mins, edges), sid = best
            v["done"].append({"station_id": sid, "edge_ids": v["pending"] + edges})
            v["pending"] = []
    return to_solution(case, [v["done"] for v in vans]), {"replans": log}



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
