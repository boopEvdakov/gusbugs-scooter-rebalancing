"""Scooter rebalancing benchmark - evaluator.

Runs a rebalancing policy on a scenario file (easy / medium / hard) and scores it.
Only numpy is needed. The evaluator owns the world: it replays the fixed list of ride
requests from the scenario, checks every van route against the hard constraints and
only executes valid vans.

    python bench.py scenarios/medium.json                       # built-in baselines
    python bench.py scenarios/hard.json --policy my_module:MyPolicy --log run.json

See README.md for the scenario format and the policy API.
"""
import argparse
import copy
import heapq
import importlib
import json
import math
import sys
import time

import numpy as np

CREW_HANDLING = {1: 1.0, 2: 0.6}      # loading time factor: two people load faster
CREW_STOP = {1: 1.0, 2: 0.75}         # parking / walking to the scooters
UNREACHABLE_MIN = 1.0e4               # travel time to a zone cut off by closures
UNREACHABLE_KM = 500.0


# ============================================================================ road graph with traffic
_TABLES = {}                          # (city fingerprint, traffic level, blocked cells) -> (minutes, km)


class Roads:
    """The van road network: a weighted graph over the city grid (land blocks and bridges, 8 neighbours,
    no corner cutting through water - the same graph as the A* of the course). The weight of an edge
    is its TRAVEL TIME, which changes during the day:

        minutes(a -> b) = km(a, b) / free_kmh * 60 * (1 + hour_factor[hour] * (cong[a] + cong[b]) / 2)

    cong[cell] in [0, 1] is how jam-prone the block is (offices, metro and bridges jam the most) and
    hour_factor[] is the city's traffic profile (morning and evening peaks). Blocked cells (a bridge
    under repair, an accident) are removed from the graph.

    tables(hour, blocked) -> (minutes[Z, Z], km[Z, Z]): all-pairs fastest paths (Uniform-Cost Search,
    i.e. Dijkstra) and the length of each fastest path. path(a, b, hour, blocked) -> list of cells (A*)."""

    def __init__(self, sc):
        c = sc["city"]
        self.R, self.C, self.cell_km = int(c["rows"]), int(c["cols"]), float(c["cell_km"])
        self.passable = np.ones((self.R, self.C), bool)
        for r, cc in c["water"]:
            self.passable[r, cc] = False
        for r, cc in c.get("bridges", []):
            self.passable[r, cc] = True
        self.cells = [(int(z["r"]), int(z["c"])) for z in c["zones"]]
        self.Z = len(self.cells)
        tr = sc.get("traffic") or {}
        self.free_kmh = float(tr.get("free_kmh", sc["vans"].get("speed_kmh", 20.0)))
        self.hour_factor = [float(x) for x in tr.get("hour_factor", [0.0] * 24)]
        self.cong = np.zeros((self.R, self.C))
        tc = tr.get("type_congestion")
        if tc:
            names = c.get("poi_names")
            for z, (r, cc) in zip(c["zones"], self.cells):
                self.cong[r, cc] = tc.get(names[int(np.argmax(z["poi"]))], 0.0)
            for r, cc in c.get("bridges", []):
                self.cong[r, cc] = float(tr.get("bridge_congestion", 1.0))
        self.levels = sorted(set(self.hour_factor))
        self.index = {cell: i for i, cell in enumerate(self.cells)}
        self._fast = {}
        self.key = (self.R, self.C, self.cell_km, self.free_kmh, tuple(map(tuple, c["water"])),
                    tuple(map(tuple, c.get("bridges", []))), tuple(self.cells), tuple(self.hour_factor),
                    tuple(sorted((tc or {}).items())), float(tr.get("bridge_congestion", 1.0)))

    def _steps(self, cell, open_):
        r, c = cell
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if not dr and not dc:
                    continue
                nr, nc = r + dr, c + dc
                if not (0 <= nr < self.R and 0 <= nc < self.C) or not open_[nr, nc]:
                    continue
                if dr and dc and not (open_[r, nc] and open_[nr, c]):
                    continue
                yield (nr, nc), self.cell_km * (1.4 if dr and dc else 1.0)

    def _open(self, blocked):
        open_ = self.passable.copy()
        for r, c in blocked:
            open_[r, c] = False
        return open_

    def _edge_min(self, a, b, km, f):
        return km / self.free_kmh * 60.0 * (1.0 + f * (self.cong[a] + self.cong[b]) / 2.0)

    def tables(self, hour, blocked=()):
        fast = (int(hour) % 24, blocked if isinstance(blocked, tuple) else tuple(map(tuple, blocked)))
        hit = self._fast.get(fast)
        if hit is not None:
            return hit
        out = self._tables(hour, blocked)
        self._fast[fast] = out
        return out

    def _tables(self, hour, blocked=()):
        f = self.hour_factor[int(hour) % 24]
        blocked = tuple(sorted({(int(r), int(c)) for r, c in blocked}))
        key = (self.key, f, blocked)
        if key not in _TABLES:
            open_ = self._open(blocked)
            T = np.full((self.Z, self.Z), UNREACHABLE_MIN)
            K = np.full((self.Z, self.Z), UNREACHABLE_KM)
            index = {cell: i for i, cell in enumerate(self.cells)}
            for i, src in enumerate(self.cells):
                if not open_[src]:
                    T[i, i], K[i, i] = 0.0, 0.0
                    continue
                best = {src: (0.0, 0.0)}
                heap = [(0.0, 0.0, src)]
                done = set()
                while heap:                                   # Uniform-Cost Search on travel time
                    t, km, cur = heapq.heappop(heap)
                    if cur in done:
                        continue
                    done.add(cur)
                    j = index.get(cur)
                    if j is not None:
                        T[i, j], K[i, j] = t, km
                    for nxt, step in self._steps(cur, open_):
                        nt = t + self._edge_min(cur, nxt, step, f)
                        if nxt not in done and nt < best.get(nxt, (1e18,))[0] - 1e-12:
                            best[nxt] = (nt, km + step)
                            heapq.heappush(heap, (nt, km + step, nxt))
            _TABLES[key] = (T, K)
        return _TABLES[key]

    def path(self, a, b, hour, blocked=()):
        """A* (Week 6) between zones a and b on the travel-time graph of this hour: f = g + h with
        h = straight-line distance at free-flow speed (admissible: jams only make roads slower)."""
        f = self.hour_factor[int(hour) % 24]
        open_ = self._open(blocked)
        start, goal = self.cells[a], self.cells[b]
        h = lambda x: math.hypot(x[0] - goal[0], x[1] - goal[1]) * self.cell_km / self.free_kmh * 60.0
        g, parent, heap, done = {start: 0.0}, {start: None}, [(h(start), 0.0, start)], set()
        while heap:
            _, gc, cur = heapq.heappop(heap)
            if cur in done:
                continue
            if cur == goal:
                break
            done.add(cur)
            for nxt, step in self._steps(cur, open_):
                ng = gc + self._edge_min(cur, nxt, step, f)
                if ng < g.get(nxt, 1e18) - 1e-12:
                    g[nxt], parent[nxt] = ng, cur
                    heapq.heappush(heap, (ng + h(nxt), ng, nxt))
        if goal not in parent:
            return []
        out, cur = [], goal
        while cur is not None:
            out.append([int(cur[0]), int(cur[1])])
            cur = parent[cur]
        return out[::-1]


# ============================================================================ world
class World:
    def __init__(self, sc):
        self.sc = sc
        c = sc["city"]
        self.Z = len(c["zones"])
        self.depots = [int(d) for d in c.get("depots", [c["depot"]])]
        self.depot = self.depots[0]
        self.D = np.array(c["road_km"], float)
        rc = np.array([[z["r"], z["c"]] for z in c["zones"]], float)
        diff = rc[:, None, :] - rc[None, :, :]
        self.euclid = np.sqrt((diff ** 2).sum(-1)) * c["cell_km"]
        self.rules = sc["rules"]
        self.vans = sc["vans"]
        f = sc["fleet"]
        self.N = f["n_scooters"]
        self.pos = np.array(f["initial_zone"], int)
        self.battery = np.array(f["initial_battery"], float)
        self.charging = np.zeros(self.N, bool)
        self.collected_from = self.pos.copy()
        self.busy = np.zeros(self.N, bool)            # rented this hour -> available next hour
        R = self.rules
        self.near = [np.flatnonzero((self.euclid[z] > 0) & (self.euclid[z] <= R["walk_radius_km"]))
                     for z in range(self.Z)]
        self.events = sc.get("events", [])
        self.sensitive = sc.get("sensitive", [])
        self.roads = Roads(sc)
        self.base_D = self.D
        self.closed = np.zeros(self.Z, bool)
        self.active_events = []
        self.blocked = ()                              # road cells closed today (announced)
        self.day = 0

    def set_day(self, day):
        """Apply the city's announced events for this day: road closures change the van road
        network, construction sites close zones (no rides from them, no parking in them)."""
        self.day = day
        self.active_events = [e for e in self.events if e["start_day"] <= day <= e["end_day"]]
        self.closed[:] = False
        blocked = []
        for e in self.active_events:
            if e["type"] == "road_closure":
                blocked += [tuple(c) for c in e["cells"]]
            if e["type"] == "construction":
                self.closed[e["zones"]] = True
        self.blocked = tuple(blocked)
        free = int(np.argmin(self.roads.hour_factor))
        self.D = self.roads.tables(free, self.blocked)[1]       # km of today's network at free flow

    def tables(self, hour, extra=()):
        """(minutes, km) between zones for a van leaving at this hour, today's closures + extra cells."""
        return self.roads.tables(hour, tuple(self.blocked) + tuple(map(tuple, extra)))

    def quiet_caps(self, hour):
        """Quiet zones (schools, hospitals, tourist squares, theatres): max parked scooters now."""
        caps = {}
        for s in self.sensitive:
            if s["start_hour"] <= hour < s["end_hour"]:
                caps[int(s["zone"])] = min(caps.get(int(s["zone"]), 10 ** 9), int(s["cap"]))
        return caps

    def parked(self):
        return np.bincount(self.pos[~self.charging], minlength=self.Z)

    def nearest_depot(self, z):
        return min(self.depots, key=lambda d: self.base_D[z, d])

    def available(self):
        return ((~self.charging) & (~self.busy) & (self.battery >= self.rules["min_battery"])
                & ~self.closed[self.pos])

    def counts(self):
        return np.bincount(self.pos[self.available()], minlength=self.Z)

    # ------------------------------------------------------------------ vans
    def run_op(self, op, routes, hour, policy=None, incident=None, obs=None):
        """Validate and execute the routes of one operation.

        * Every van is first checked on the announced road network (today's closures, traffic of the
          hour it drives in). A van whose route breaks a hard constraint is rejected as a whole.
        * incident = {minute, cells, name}: an accident blocks road cells `minute` minutes after the
          operation starts. Nobody knew it in advance. Every van learns about it when it leaves its next
          stop, and the policy may re-plan the rest of each van's route: policy.replan(obs, vans, op).
          From then on all legs use the new network: unreachable stops are skipped, and a van that
          cannot be back at its depot before the end of its shift counts a violation."""
        V, E = self.vans, self.sc.get("economics", {})
        cap = V["capacity"]
        crew = int(op.get("crew", V.get("crew", 1)))
        pools = {d: [int(i) for i in np.flatnonzero(self.charging & (self.pos == d))] for d in self.depots} \
            if op["name"] == "deploy" else {d: [] for d in self.depots}
        res = dict(km=0.0, violations=[], moved=0, vans_used=0, routes=[], shift_min=op["shift_min"], shift_cost=0.0,
                   sheets=[], makespan_min=0.0, incident=None)
        taken = set()
        caps = self.quiet_caps(hour)
        parked = self.parked()
        start = hour * 60
        shared = {}                                       # net drops per zone of the vans accepted so far
        accepted = []                                     # (van index, depot, run, remaining stops)
        for v, route in enumerate(routes or []):
            dep, stops = (int(route.get("depot", self.depot)), route.get("stops", [])) if isinstance(route, dict) \
                else (self.depot, route)
            if v >= op["vans"]:
                res["violations"].append(f"van {v}: only {op['vans']} vans available")
                continue
            if dep not in self.depots:
                res["violations"].append(f"van {v}: {dep} is not a depot")
                continue
            dry = _VanRun(self, op, dep, list(pools[dep]), set(taken), cap, crew, caps, parked, start, dict(shared))
            ok, why, _ = dry.run(stops)
            if ok:
                ok, why = dry.finish()
            if not ok:
                res["violations"].append(f"van {v}: {why}")
                continue
            moved = {i for i, _ in dry.moves}              # loaded but not delivered: back to the pool
            pools[dep][:] = [i for i in pools[dep] if i not in moved]
            taken |= dry.touched
            shared.clear()
            shared.update(dry.shared)
            accepted.append((v, dep, dry, list(stops)))
        if incident is not None and accepted:              # the day really goes differently: drive again
            pools = {d: [int(i) for i in np.flatnonzero(self.charging & (self.pos == d))] for d in self.depots}                 if op["name"] == "deploy" else {d: [] for d in self.depots}
            taken, shared, real = set(), {}, []
            for v, dep, _, stops in accepted:              # until the news about the incident arrives
                run = _VanRun(self, op, dep, pools[dep], taken, cap, crew, caps, parked, start, shared,
                              incident=incident)
                run.lenient = True
                _, _, rest = run.run(stops, split_at=float(incident["minute"]))
                taken |= run.touched
                real.append((v, dep, run, rest))
            accepted = real
            cells = [tuple(c) for c in incident["cells"]]
            info = [dict(van=v, depot=dep, zone=int(r.cur), minute=round(r.t, 1), onboard=len(r.onboard),
                         remaining=rest) for v, dep, r, rest in accepted]
            new, replanned = None, False
            if hasattr(policy, "replan"):
                T, K = self.tables(hour + int(incident["minute"]) // 60, cells)
                o = dict(obs or {}, minute=start + int(incident["minute"]), incident=dict(incident),
                         blocked_cells=[list(c) for c in self.blocked] + [list(c) for c in cells],
                         travel_min=T, travel_km=K)
                new = policy.replan(o, info, op)
                replanned = isinstance(new, list) and len(new) == len(accepted)
            for k, (v, dep, r, rest) in enumerate(accepted):
                plan = new[k] if replanned and isinstance(new[k], list) else rest
                r.run(plan)
                r.finish()
                taken |= r.touched
                r.replanned = replanned
                if r.overtime > 1e-6:
                    res["violations"].append(f"van {v}: back {r.t:.0f} min > shift {op['shift_min']} min "
                                             f"after the incident")
            res["incident"] = dict(name=incident.get("name", "incident"), minute=int(incident["minute"]),
                                   cells=[list(c) for c in cells], replanned=replanned,
                                   vans_notified=sum(1 for *_, rest in accepted if rest),
                                   skipped_stops=sum(r.skipped for _, _, r, _ in accepted),
                                   overtime_min=round(sum(r.overtime for _, _, r, _ in accepted), 1))
        for v, dep, run, _ in accepted:                    # commit
            for i, z in run.moves:
                parked[self.pos[i]] -= 0 if self.charging[i] else 1
                self.pos[i] = z
                parked[z] += 1
                if op["name"] == "deploy":
                    self.charging[i] = False
            res["km"] += run.km
            res["moved"] += len(run.moves)
            res["vans_used"] += 1
            res["shift_cost"] += E.get("van_per_shift", 1500) + (crew - 1) * E.get("crew_extra_per_shift", 1000)
            res["routes"].append(dict(depot=dep, events=run.events) if len(self.depots) > 1 else run.events)
            res["sheets"].append(dict(van=v, depot=dep, start_min=start, finish_min=round(run.t, 1),
                                      km=round(run.km, 2), replanned=run.replanned, legs=run.sheet))
            res["makespan_min"] = max(res["makespan_min"], round(run.t, 1))
        if op["name"] == "deploy":                # charged scooters not delivered stay at their depot
            self.charging[:] = False
        return res

    def run_op_live(self, op, routes, hour, policy=None, incidents=(), obs=None):
        """Live mode of the map app: any number of unannounced road incidents during one operation.

        The routes are first checked on the announced network exactly as in run_op. Then the vans drive
        until the first incident; a van on a leg stops at the block it is in (cut_legs). Every van reports
        where it is, the policy re-plans the rest (policy.replan), the vans drive on until the next incident,
        and so on. Used only by the live mode of the app; the benchmark uses run_op."""
        incidents = sorted(incidents or [], key=lambda inc: float(inc["minute"]))
        if not incidents:
            return self.run_op(op, routes, hour, policy=policy, obs=obs)
        V, E = self.vans, self.sc.get("economics", {})
        cap = V["capacity"]
        crew = int(op.get("crew", V.get("crew", 1)))
        mk_pools = lambda: {d: [int(i) for i in np.flatnonzero(self.charging & (self.pos == d))] for d in self.depots} \
            if op["name"] == "deploy" else {d: [] for d in self.depots}
        pools = mk_pools()
        res = dict(km=0.0, violations=[], moved=0, vans_used=0, routes=[], shift_min=op["shift_min"], shift_cost=0.0,
                   sheets=[], makespan_min=0.0, incidents=[])
        taken = set()
        caps = self.quiet_caps(hour)
        parked = self.parked()
        start = hour * 60
        shared = {}
        accepted = []
        for v, route in enumerate(routes or []):
            dep, stops = (int(route.get("depot", self.depot)), route.get("stops", [])) if isinstance(route, dict) \
                else (self.depot, route)
            if v >= op["vans"] or dep not in self.depots:
                res["violations"].append(f"van {v}: not available")
                continue
            dry = _VanRun(self, op, dep, list(pools[dep]), set(taken), cap, crew, caps, parked, start, dict(shared))
            ok, why, _ = dry.run(stops)
            if ok:
                ok, why = dry.finish()
            if not ok:
                res["violations"].append(f"van {v}: {why}")
                continue
            moved = {i for i, _ in dry.moves}
            pools[dep][:] = [i for i in pools[dep] if i not in moved]
            taken |= dry.touched
            shared.clear()
            shared.update(dry.shared)
            accepted.append((v, dep, list(stops)))
        pools = mk_pools()
        taken, shared, runs = set(), {}, []
        for v, dep, stops in accepted:
            run = _VanRun(self, op, dep, pools[dep], taken, cap, crew, caps, parked, start, shared,
                          incidents=incidents, cut_legs=True)
            run.lenient = True
            runs.append([v, dep, run, stops])
        known = []
        for inc in incidents:
            m = float(inc["minute"])
            for item in runs:                              # drive until the news arrives
                v, dep, run, rest = item
                _, _, item[3] = run.run(rest, split_at=m)
                taken |= run.touched
            known.append(inc)
            cells = [tuple(c) for k in known for c in k["cells"]]
            info = [dict(van=v, depot=dep, zone=int(r.cur), minute=round(r.t, 1), onboard=len(r.onboard),
                         remaining=rest) for v, dep, r, rest in runs]
            replanned = False
            if hasattr(policy, "replan") and any(i["remaining"] for i in info):
                T, K = self.tables(hour + int(m) // 60, cells)
                o = dict(obs or {}, minute=start + int(m), incident=dict(inc),
                         blocked_cells=[list(c) for c in self.blocked] + [list(c) for c in cells],
                         travel_min=T, travel_km=K)
                new = policy.replan(o, info, op)
                replanned = isinstance(new, list) and len(new) == len(runs)
                if replanned:
                    for item, plan in zip(runs, new):
                        if isinstance(plan, list):
                            item[3] = plan
            res["incidents"].append(dict(name=inc.get("name", "incident"), minute=m, cells=[list(c) for c in inc["cells"]],
                                         replanned=replanned, vans_on_road=sum(1 for i in info if i["remaining"]),
                                         where=[dict(van=i["van"], zone=i["zone"], minute=i["minute"]) for i in info]))
        for v, dep, r, rest in runs:
            r.run(rest)
            r.finish()
            taken |= r.touched
            if r.overtime > 1e-6:
                res["violations"].append(f"van {v}: back {r.t:.0f} min > shift {op['shift_min']} min after the incidents")
        for v, dep, run, _ in runs:                        # commit
            for i, z in run.moves:
                parked[self.pos[i]] -= 0 if self.charging[i] else 1
                self.pos[i] = z
                parked[z] += 1
                if op["name"] == "deploy":
                    self.charging[i] = False
            res["km"] += run.km
            res["moved"] += len(run.moves)
            res["vans_used"] += 1
            res["shift_cost"] += E.get("van_per_shift", 1500) + (crew - 1) * E.get("crew_extra_per_shift", 1000)
            res["sheets"].append(dict(van=v, depot=dep, start_min=start, finish_min=round(run.t, 1),
                                      km=round(run.km, 2), skipped=run.skipped, legs=run.sheet))
            res["makespan_min"] = max(res["makespan_min"], round(run.t, 1))
        if op["name"] == "deploy":
            self.charging[:] = False
        return res

    # ------------------------------------------------------------------ riders
    def serve_hour(self, requests, hour, bonus=None, rng=None):
        """requests: rows [hour, minute, zone, dest, walk]. Returns trips, lost, left, outcome
        and the paid incentives."""
        R = self.rules
        avail = self.available()
        stock = [[] for _ in range(self.Z)]
        order = np.flatnonzero(avail)
        order = order[np.argsort(self.battery[order], kind="stable")]       # best battery last
        for i in order:
            stock[self.pos[i]].append(int(i))
        caps = self.quiet_caps(hour)
        parked = self.parked()
        bonus = {int(z): float(v) for z, v in (bonus or {}).items() if not self.closed[int(z)]}
        open_ok = lambda x: not self.closed[x] and not (x in caps and parked[x] >= caps[x])
        trips, lost, outcome = [], [], []
        paid, nudged = 0.0, 0
        for _, minute, z, d, walk in requests:
            o = z
            if not stock[z]:
                cand = [n for n in self.near[z] if stock[n]] if walk else []
                if not cand:
                    lost.append((minute, z))
                    outcome.append(None)
                    continue
                o = max(cand, key=lambda n: (len(stock[n]), -n))
            disc = 0.0
            if bonus and rng is not None:               # incentive: "park in zone b and get a discount"
                near_b = [b for b in bonus if b != d and self.euclid[d, b] <= R["walk_radius_km"] and open_ok(b)]
                if near_b:
                    b = max(near_b, key=lambda x: (bonus[x], -self.euclid[d, x]))
                    if rng.random() < min(0.6, bonus[b] / 50.0):
                        d, disc = b, bonus[b]
            if not open_ok(d):                          # construction site or full quiet zone: park nearby
                ok_z = [x for x in range(self.Z) if open_ok(x)]
                d = int(min(ok_z, key=lambda x: self.euclid[d, x]))
            i = stock[o].pop()
            km = self.euclid[o, d] * R["ride_km_factor"] + R["ride_km_offset"]
            minutes = R["ride_min_base"] + R["ride_min_per_km"] * km
            self.battery[i] -= R["battery_base"] + R["battery_per_km"] * km
            parked[self.pos[i]] -= 1
            self.pos[i] = d
            parked[d] += 1
            self.busy[i] = True
            paid += disc
            nudged += disc > 0
            trips.append(dict(minute=int(minute), zone=int(z), origin=int(o), dest=int(d),
                              scooter=i, km=round(float(km), 2), minutes=round(float(minutes), 1),
                              discount=disc))
            outcome.append(trips[-1])
        left = np.array([len(s) for s in stock])
        return trips, lost, left, outcome, paid, nudged

    def quiet_excess(self, hour):
        """Scooters parked above the limit in quiet zones this hour (exposure)."""
        caps = self.quiet_caps(hour)
        if not caps:
            return 0
        parked = self.parked()
        return int(sum(max(0, parked[z] - c) for z, c in caps.items()))


class _VanRun:
    """One van driving its stops. Travel time of each leg depends on the clock (traffic) and on the
    roads closed at that moment. strict mode (default) = the plan as submitted must be feasible;
    lenient mode (after an unforeseen incident) = the van does what is still physically possible."""

    def __init__(self, world, op, depot, pool, taken, cap, crew, caps, parked, start, shared, incident=None,
                 incidents=None, cut_legs=False):
        V = world.vans
        self.w, self.op, self.depot, self.pool, self.taken = world, op, depot, pool, taken
        self.cap, self.caps, self.parked, self.start = cap, caps, parked, start
        self.per = V["per_scooter_min"] * CREW_HANDLING.get(crew, 0.6)
        self.stop_min = V["stop_min"] * CREW_STOP.get(crew, 0.75)
        self.reload_min = V["reload_min"]
        self.incident = incident
        self.incidents = list(incidents) if incidents is not None else ([incident] if incident is not None else [])
        self.cut_legs = cut_legs                 # live mode: a van on a leg stops at the block it is in
        self.cur, self.t, self.km = depot, 0.0, 0.0
        self.onboard, self.moves, self.touched, self.events, self.sheet = [], [], set(), [], []
        self.shared = shared                 # net drops per zone by all vans of this operation so far
        self.lenient, self.replanned, self.skipped, self.overtime = False, False, 0, 0.0
        if op["name"] == "deploy":
            self.onboard = self.pool[:cap]
            del self.pool[:cap]

    def _active_cells(self, t=None):
        t = self.t if t is None else t
        cells = []
        for inc in self.incidents:
            if t >= float(inc["minute"]):
                cells += [tuple(c) for c in inc["cells"]]
        return tuple(cells)

    def _leg(self, a, b):
        T, K = self.w.tables((self.start + int(self.t)) // 60, self._active_cells())
        return float(T[a, b]), float(K[a, b])

    def _cut(self, a, b, lt, split_at):
        """Live mode: the van left a before split_at and arrives after it. Return (zone, minutes, km) of the
        first block on its A* path that it reaches at or after split_at, or None (it is already arriving)."""
        roads, hour = self.w.roads, (self.start + int(self.t)) // 60
        cells = roads.path(a, b, hour, tuple(self.w.blocked) + self._active_cells())
        if len(cells) < 3:
            return None
        f = roads.hour_factor[int(hour) % 24]
        cum_t, cum_k = [0.0], [0.0]
        for (r1, c1), (r2, c2) in zip(cells, cells[1:]):
            step = roads.cell_km * (1.4 if r1 != r2 and c1 != c2 else 1.0)
            cum_t.append(cum_t[-1] + roads._edge_min((r1, c1), (r2, c2), step, f))
            cum_k.append(cum_k[-1] + step)
        scale = lt / cum_t[-1] if cum_t[-1] > 0 else 1.0
        closed = set(self._active_cells(split_at))      # including the block announced right now
        zone_at = lambda j: roads.index.get(tuple(cells[j]))

        def back_from(j):                                # last open block before index j (not the start)
            for k in range(j - 1, 0, -1):
                if tuple(cells[k]) not in closed and zone_at(k) is not None:
                    return zone_at(k), cum_t[k] * scale, cum_k[k]
            return None
        for i in range(1, len(cells) - 1):
            if self.t + cum_t[i] * scale < split_at - 1e-9:
                continue
            for j in range(i, len(cells) - 1):           # the next block ahead where the van can stop
                if tuple(cells[j]) in closed:
                    return back_from(j)                  # an accident ahead: stop before it
                if zone_at(j) is not None:
                    return zone_at(j), cum_t[j] * scale, cum_k[j]
            return None
        return None

    def _fail(self, why):
        if self.lenient:
            self.skipped += 1
            return None
        return why

    def run(self, stops, split_at=None):
        """Returns (ok, why, remaining stops). With split_at the van stops before the first leg that
        starts at or after that minute (the moment it hears about the incident)."""
        w, op = self.w, self.op
        for idx, st in enumerate(stops):
            if split_at is not None and self.t >= split_at:
                return True, "", list(stops[idx:])
            z = int(st.get("zone", -1))
            if not 0 <= z < w.Z:
                why = self._fail(f"unknown zone {z}")
                if why:
                    return False, why, []
                continue
            lt, lk = self._leg(self.cur, z)
            if lt >= UNREACHABLE_MIN:
                why = self._fail(f"zone {z} cannot be reached (roads closed)")
                if why:
                    return False, why, []
                continue
            if self.cut_legs and split_at is not None and self.t < split_at < self.t + lt:
                cut = self._cut(self.cur, z, lt, split_at)
                if cut is not None:                       # on the road when the news comes: stop at this block
                    zc, ct, ck = cut
                    self.sheet.append(dict(zone=int(zc), action="pass", qty=0, depart_min=round(self.t, 1),
                                           arrive_min=round(self.t + ct, 1), leave_min=round(self.t + ct, 1),
                                           leg_min=round(ct, 1), leg_km=round(ck, 2), from_zone=int(self.cur)))
                    self.km += ck
                    self.t += ct
                    self.cur = zc
                    return True, "", list(stops[idx:])
            depart = self.t
            self.km += lk
            self.t += lt
            arrive = self.t
            act, qty = "pass", 0
            if "pick" in st or "drop" in st:
                self.t += self.stop_min
            if st.get("reload"):
                if z != self.depot or op["name"] != "deploy":
                    why = self._fail("reload only at the van's own depot during deploy")
                    if why:
                        return False, why, []
                else:
                    k = min(self.cap - len(self.onboard), len(self.pool))
                    self.onboard += self.pool[:k]
                    del self.pool[:k]
                    self.t += self.reload_min
                    self.events.append([z, 0])
                    act, qty = "reload", k
            if "pick" in st:
                if op["name"] == "deploy":
                    why = self._fail("no picks during deploy")
                    if why:
                        return False, why, []
                else:
                    ids = [int(i) for i in st["pick"]]
                    bad = [i for i in ids if not 0 <= i < w.N or w.pos[i] != z or w.charging[i]
                           or i in self.taken or i in self.touched or i in self.onboard]
                    if bad and not self.lenient:
                        return False, f"scooter {bad[0]} cannot be picked at zone {z}", []
                    ids = [i for i in ids if i not in bad]
                    if len(self.onboard) + len(ids) > self.cap:
                        if not self.lenient:
                            return False, f"capacity {self.cap} exceeded at zone {z}", []
                        ids = ids[:self.cap - len(self.onboard)]
                    self.onboard += ids
                    self.touched |= set(ids)
                    self.shared[z] = self.shared.get(z, 0) - len(ids)
                    self.t += self.per * len(ids)
                    self.events.append([z, len(ids)])
                    act, qty = "pick", len(ids)
            if "drop" in st:
                k = int(st["drop"])
                if k > 0 and w.closed[z] and z not in w.depots:
                    why = self._fail(f"zone {z} is closed (construction): no parking")
                    if why:
                        return False, why, []
                    k = 0
                if k > 0 and z in self.caps and self.parked[z] + self.shared.get(z, 0) + k > self.caps[z]:
                    if not self.lenient:
                        return False, f"zone {z} is a quiet zone now (limit {self.caps[z]} scooters)", []
                    k = max(0, self.caps[z] - self.parked[z] - self.shared.get(z, 0))
                if k < 0 or k > len(self.onboard):
                    if not self.lenient:
                        return False, f"drop {k} with only {len(self.onboard)} on board at zone {z}", []
                    k = max(0, min(k, len(self.onboard)))
                for _ in range(k):
                    self.moves.append((self.onboard.pop(0), z))
                self.shared[z] = self.shared.get(z, 0) + k
                self.t += self.per * k
                self.events.append([z, -k])
                act, qty = "drop", k
            self.sheet.append(dict(zone=z, action=act, qty=qty, depart_min=round(depart, 1),
                                   arrive_min=round(arrive, 1), leave_min=round(self.t, 1),
                                   leg_min=round(lt, 1), leg_km=round(lk, 2), from_zone=int(self.cur)))
            self.cur = z
        return True, "", []

    def finish(self):
        """Drive back to the depot; check the shift."""
        lt, lk = self._leg(self.cur, self.depot)
        depart = self.t
        self.km += min(lk, UNREACHABLE_KM)
        self.t += lt
        self.sheet.append(dict(zone=int(self.depot), action="return", qty=0, depart_min=round(depart, 1),
                               arrive_min=round(self.t, 1), leave_min=round(self.t, 1), leg_min=round(lt, 1),
                               leg_km=round(lk, 2), from_zone=int(self.cur)))
        self.cur = self.depot
        if self.t > self.op["shift_min"] + 1e-6:
            if not self.lenient:
                return False, f"shift {self.t:.0f} min > {self.op['shift_min']} min"
            self.overtime = self.t - self.op["shift_min"]
        if self.op["name"] != "deploy":                     # leftovers go back to the depot
            for i in self.onboard:                          # (deploy: they stay in the charged pool)
                self.moves.append((i, self.depot))
            self.touched |= set(self.onboard)
        else:
            self.pool.extend(self.onboard)
        self.onboard = []
        self.touched |= {i for i, _ in self.moves}
        return True, ""


# ============================================================================ observation
def observation(world, sc, day, hour, last_trips):
    cal = sc["calendar"][day]
    T, K = world.tables(hour)
    return dict(day=day, hour=hour, date=cal["date"], dow=cal["dow"], day_kind=cal["kind"],
                blocked_cells=[list(c) for c in world.blocked], travel_min=T, travel_km=K,
                scooter_zone=world.pos.copy(), battery=world.battery.copy(),
                charging=world.charging.copy(), available=world.available(),
                collected_from=world.collected_from.copy(), counts=world.counts(),
                last_hour_trips=last_trips, road_km=world.D, closed_zones=np.flatnonzero(world.closed),
                events=[{k: v for k, v in e.items() if k != "road_km"} for e in world.active_events],
                depots=list(world.depots), quiet_now=world.quiet_caps(hour))


# ============================================================================ baselines
class NoRebalance:
    """Charge overnight and bring every scooter back where it was collected."""

    def reset(self, scenario):
        self.sc = scenario
        self.depot = scenario["city"]["depot"]

    def deploy(self, obs, charged_ids, op):
        counts = np.bincount(obs["collected_from"][charged_ids], minlength=len(self.sc["city"]["zones"]))
        return depot_routes(self.sc, counts, op, obs)

    def plan(self, obs, op):
        return []

    def end_of_day(self, day_log):
        pass


class StaticMapLayout(NoRebalance):
    """Every morning spread charged scooters proportionally to map POI density."""

    def deploy(self, obs, charged_ids, op):
        poi = np.array([sum(z["poi"]) for z in self.sc["city"]["zones"]])
        field = np.bincount(obs["scooter_zone"][~obs["charging"]], minlength=len(poi))
        ideal = poi / poi.sum() * (field.sum() + len(charged_ids))
        w = np.maximum(ideal - field, 0)
        counts = np.floor(len(charged_ids) * w / w.sum()).astype(int)
        counts[np.argsort(-w)[: len(charged_ids) - counts.sum()]] += 1
        return depot_routes(self.sc, counts, op, obs)


def depot_routes(sc, counts, op, obs=None):
    """Helper: nearest-neighbour delivery routes from the depot(s) that respect capacity and
    shift (other teams may reuse it). counts[z] = scooters to drop in zone z.
    With obs it uses today's road network, moves drops out of closed zones and, with several
    depots, serves every zone from the nearest depot that still has charged scooters."""
    V = sc["vans"]
    depots = list(obs["depots"]) if obs is not None else [sc["city"]["depot"]]
    D = np.asarray(obs["road_km"]) if obs is not None else np.array(sc["city"]["road_km"])
    clock = Clock(Roads(sc), op["hour"], obs["blocked_cells"] if obs is not None else ())
    counts = np.array(counts, int).copy()
    if obs is not None and len(obs["closed_zones"]):
        closed = set(int(z) for z in obs["closed_zones"])
        open_z = [z for z in range(len(counts)) if z not in closed]
        for z in closed:
            if counts[z]:
                nz = min(open_z, key=lambda x: D[z, x])
                counts[nz] += counts[z]
                counts[z] = 0
    if obs is not None:
        pool = {d: int((obs["charging"] & (obs["scooter_zone"] == d)).sum()) for d in depots}
    else:
        pool = {depots[0]: int(counts.sum())}
    todo_by = {d: {} for d in depots}
    for z in np.argsort(-counts):
        q = int(counts[z])
        while q > 0:
            cand = [d for d in depots if pool[d] > 0]
            if not cand:
                break
            d = min(cand, key=lambda x: D[x, z])
            k = min(q, pool[d])
            todo_by[d][int(z)] = todo_by[d].get(int(z), 0) + k
            pool[d] -= k
            q -= k
    total = sum(sum(t.values()) for t in todo_by.values()) or 1
    routes = []
    for d in depots:
        todo = todo_by[d]
        if not todo:
            continue
        nv = max(1, round(op["vans"] * sum(todo.values()) / total))
        nv = min(nv, op["vans"] - len(routes))
        for stops in _single_depot_routes(V, D, d, dict(todo), nv, op["shift_min"], clock):
            routes.append(stops if len(depots) == 1 else {"depot": d, "stops": stops})
    return routes


def _single_depot_routes(V, D, depot, todo, n_vans, shift, clock):
    cap = V["capacity"]
    stock = sum(todo.values())
    out = []
    for _ in range(n_vans):
        if not todo or stock == 0:
            break
        load = min(cap, stock)                      # a van leaves the depot as full as possible
        stock -= load
        cur, t, stops = depot, 0.0, []
        while todo:
            z = min(todo, key=lambda x: D[cur, x])
            if load == 0:
                if stock == 0:
                    break
                tt = clock.minutes(cur, depot, t) + V["reload_min"]
                if t + tt + clock.minutes(depot, z, t + tt) > shift:
                    break
                stops.append({"zone": depot, "reload": True})
                t += tt
                cur = depot
                load = min(cap, stock)
                stock -= load
            k = min(load, todo[z])
            tt = clock.minutes(cur, z, t) + V["stop_min"] + V["per_scooter_min"] * k
            if t + tt + clock.minutes(z, depot, t + tt) > shift:
                break
            stops.append({"zone": z, "drop": k})
            t += tt
            cur, load = z, load - k
            todo[z] -= k
            if todo[z] == 0:
                del todo[z]
        stock += load                               # whatever is left on board goes back
        out.append(stops)
    return out


class Clock:
    """Travel time between zones for a van that left at `hour`, as a function of the minutes driven
    so far (the traffic changes while it drives). Policies may use it for their own planning."""

    def __init__(self, roads, hour, blocked=()):
        self.roads, self.start, self.blocked = roads, int(hour) * 60, tuple(map(tuple, blocked))

    def tables(self, t):
        return self.roads.tables((self.start + int(t)) // 60, self.blocked)

    def minutes(self, a, b, t):
        return float(self.tables(t)[0][a, b])

    def km(self, a, b, t):
        return float(self.tables(t)[1][a, b])


BASELINES = {"NoRebalance": NoRebalance, "StaticMapLayout": StaticMapLayout}


# ============================================================================ runner
# what a policy may see at night (P1): no hidden requests, no lost clients
POLICY_LOG_KEYS = ("day", "trips", "supply", "left", "depot", "closed", "events", "ops", "complaints")


def public_scenario(sc):
    """What a policy gets at reset: the scenario without the hidden 'truth' block. Of the complaints, only the
    undated ones (history the dispatcher already had before day 0) are included; a dated complaint is an
    observation and reaches the policy once, in the nightly report of its day."""
    out = {k: v for k, v in sc.items() if k not in ("truth", "feedback", "incidents")}   # incidents are unannounced
    out["feedback_history"] = [f for f in sc.get("feedback", []) if f.get("day") is None]
    return out


def evaluate(sc, policy, log_days=(), verbose=True):
    world = World(sc)
    policy.reset(public_scenario(sc))
    ops_by_hour = {}
    for op in sc["vans"]["operations"]:
        ops_by_hour.setdefault(op["hour"], []).append(op)
    reqs = sc["truth"]["requests"]
    incidents = {}                                   # (day, hour) -> unannounced road incident
    for inc in sc.get("incidents", []):
        incidents[(int(inc["day"]), int(inc["hour"]))] = inc
    E = sc.get("economics", dict(unlock=50, per_minute=8, van_per_km=35, van_per_shift=1500))
    per_day, log = [], {}
    t0 = time.time()
    last_trips = []
    for day in range(sc["days"]):
        day_req = np.array(reqs[day], int).reshape(-1, 5)
        world.set_day(day)
        dl = dict(day=day, trips=[], supply=[], left=[], lost=[], ops=[], hours=[], depot=[], complaints=[],
                  closed=np.flatnonzero(world.closed).tolist(),
                  events=[{k: v for k, v in e.items() if k != "road_km"} for e in world.active_events])
        km = shift_cost = paid = 0.0
        viol = vans_used = nudged = quiet = 0
        spans, incs = [], []
        for h in range(24):
            world.busy[:] = False
            pre = world.counts()
            hour_ops = []
            for op in ops_by_hour.get(h, []):
                obs = observation(world, sc, day, h, last_trips)
                if op["name"] == "deploy":
                    ids = np.flatnonzero(world.charging)
                    if not len(ids):
                        continue
                    world.battery[ids] = 100.0
                    routes = policy.deploy(obs, ids, op)
                else:
                    routes = policy.plan(obs, op)
                inc = incidents.get((day, h))
                shadow = None
                if inc is not None and routes and hasattr(policy, "replan"):
                    # paired comparison: the same routes from the same state, WITHOUT re-planning
                    tw = copy.copy(world)
                    tw.pos, tw.charging = world.pos.copy(), world.charging.copy()
                    shadow = tw.run_op(op, routes, h, policy=None, incident=inc, obs=obs)
                r = world.run_op(op, routes, h, policy=policy, incident=inc, obs=obs)
                if r["incident"] is not None:
                    r["incident"].update(makespan_min=r["makespan_min"], km=round(r["km"], 1), moved=r["moved"],
                                         violations=len(r["violations"]), day=day, hour=h, op=op["name"])
                    if shadow is not None and shadow["incident"] is not None:
                        r["incident"]["without_replan"] = dict(
                            makespan_min=shadow["makespan_min"], km=round(shadow["km"], 1), moved=shadow["moved"],
                            violations=len(shadow["violations"]), overtime_min=shadow["incident"]["overtime_min"],
                            skipped_stops=shadow["incident"]["skipped_stops"])
                if r["vans_used"]:
                    spans.append(dict(op=op["name"], hour=h, makespan_min=r["makespan_min"], vans=r["vans_used"]))
                if r["incident"]:
                    incs.append(r["incident"])
                km += r["km"]
                shift_cost += r["shift_cost"]
                viol += len(r["violations"])
                vans_used += r["vans_used"]
                hour_ops.append(dict(op=op["name"], km=round(r["km"], 2), routes=r["routes"],
                                     violations=r["violations"], makespan_min=r["makespan_min"],
                                     sheets=r["sheets"], incident=r["incident"]))
            supply = world.counts()
            quiet += world.quiet_excess(h)
            obs = observation(world, sc, day, h, last_trips)
            if hasattr(policy, "on_hour"):
                policy.on_hour(obs)
            bonus = policy.incentives(obs) if hasattr(policy, "incentives") else None
            dl["depot"].append(int(world.charging.sum()))
            rows = day_req[day_req[:, 0] == h]
            rows = rows[np.argsort(rows[:, 1], kind="stable")]
            rng = np.random.default_rng([int(sc.get("seed") or 0), day, h, 7])
            trips, lost, left, outcome, p, n = world.serve_hour(rows, h, bonus, rng)
            rate = world.rules.get("complaint_rate", 0.0)        # some clients who found nothing complain
            if rate > 0 and lost:
                rng_c = np.random.default_rng([int(sc.get("seed") or 0), day, h, 9])
                dl["complaints"] += [dict(hour=h, minute=int(m), zone=int(z), type="no_scooter")
                                     for m, z in lost if rng_c.random() < rate]
            paid += p
            nudged += n
            for tr in trips:
                tr["hour"] = h
            last_trips = trips
            dl["trips"] += trips
            dl["supply"].append(supply.tolist())
            dl["left"].append(left.tolist())
            dl["lost"] += [[h, m, z] for m, z in lost]
            dl["ops"] += [dict(hour=h, **o) for o in hour_ops]
            if day in log_days:
                dl["hours"].append(dict(pre=pre.tolist(), post=supply.tolist(), ops=hour_ops,
                                        bonus=sorted(int(z) for z in (bonus or {})),
                                        req=[[int(m), int(z), int(t["origin"]) if t else -1,
                                              int(t["dest"]) if t else int(d), t["minutes"] if t else 0]
                                             for (_, m, z, d, _), t in zip(rows, outcome)]))
            if h == 23:                                     # overnight charging (fixed rule)
                ids = np.flatnonzero((~world.charging) & (world.battery < world.rules["collect_below"]))
                world.collected_from[ids] = world.pos[ids]
                world.charging[ids] = True
                world.pos[ids] = [world.nearest_depot(z) for z in world.pos[ids]]
        for f in sc.get("feedback", []):                   # complaints posted through the API
            if f.get("day") == day:
                dl["complaints"].append(dict(hour=int(f.get("hour", 12)), zone=int(f["zone"]),
                                             type=f.get("type", "no_scooter"), text=f.get("text", "")))
        policy.end_of_day({k: dl[k] for k in POLICY_LOG_KEYS})
        n_req, n_lost = len(day_req), len(dl["lost"])
        ride_min = sum(t["minutes"] for t in dl["trips"])
        revenue = (n_req - n_lost) * E["unlock"] + ride_min * E["per_minute"] - paid
        van_cost = km * E["van_per_km"] + shift_cost
        per_day.append(dict(day=day, requests=n_req, served=n_req - n_lost, lost=n_lost,
                            served_rate=(n_req - n_lost) / max(1, n_req), van_km=round(km, 1),
                            violations=viol, ride_min_per_scooter=ride_min / world.N,
                            revenue=round(revenue), van_cost=round(van_cost), profit=round(revenue - van_cost),
                            vans_used=vans_used, incentives_paid=round(paid), nudged_rides=nudged,
                            quiet_excess=quiet, complaints=len(dl["complaints"]),
                            makespan=spans, incidents=incs,
                            events=[e["name"] for e in world.active_events],
                            lost_hz=[[h, z] for h, _, z in dl["lost"]]))
        if day in log_days:
            log[day] = dl
        if verbose:
            d = per_day[-1]
            print(f"  day {day:2d} {sc['calendar'][day]['date']}  served {100 * d['served_rate']:5.1f}%  "
                  f"van km {d['van_km']:6.1f}  violations {viol}  quiet excess {quiet}", file=sys.stderr)
    return summarize(sc, per_day, time.time() - t0), per_day, log


def summarize(sc, per_day, seconds):
    req = sum(d["requests"] for d in per_day)
    served = sum(d["served"] for d in per_day)
    days = len(per_day)
    km = sum(d["van_km"] for d in per_day) / days
    viol = sum(d["violations"] for d in per_day)
    quiet = sum(d["quiet_excess"] for d in per_day) / days
    rate = served / max(1, req)
    spans = [m["makespan_min"] for d in per_day for m in d.get("makespan", [])]
    incs = [i for d in per_day for i in d.get("incidents", [])]
    return dict(scenario=sc["name"], seed=sc.get("seed"), days=days, requests=req, served=served, served_rate=round(rate, 4),
                makespan_mean_min=round(float(np.mean(spans)), 1) if spans else 0.0,
                makespan_max_min=round(float(np.max(spans)), 1) if spans else 0.0,
                incidents=len(incs), incidents_replanned=sum(bool(i["replanned"]) for i in incs),
                incident_overtime_min=round(sum(i["overtime_min"] for i in incs), 1),
                incident_skipped_stops=sum(i["skipped_stops"] for i in incs),
                van_km_per_day=round(km, 1), violations=viol, quiet_excess_per_day=round(quiet, 1),
                revenue_per_day=round(sum(d["revenue"] for d in per_day) / days),
                profit_per_day=round(sum(d["profit"] for d in per_day) / days),
                van_cost_per_day=round(sum(d["van_cost"] for d in per_day) / days),
                incentives_per_day=round(sum(d["incentives_paid"] for d in per_day) / days),
                ride_min_per_scooter_day=round(sum(d["ride_min_per_scooter"] for d in per_day) / days, 1),
                score=round(100 * rate - 0.02 * km - 2.0 * viol / days - 0.02 * quiet, 2), seconds=round(seconds, 1))


def load_policy(spec):
    if spec in BASELINES:
        return BASELINES[spec]()
    mod, cls = spec.split(":")
    return getattr(importlib.import_module(mod), cls)()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenario")
    ap.add_argument("--policy", default=None, help="NoRebalance | StaticMapLayout | module:Class")
    ap.add_argument("--log", default=None, help="write the full event log of the run to this JSON file")
    a = ap.parse_args()
    sc = json.load(open(a.scenario, encoding="utf-8"))
    specs = [a.policy] if a.policy else list(BASELINES)
    for spec in specs:
        print(f"{sc['name']} / {spec}", file=sys.stderr)
        s, per_day, log = evaluate(sc, load_policy(spec), log_days=range(sc["days"]) if a.log else ())
        s["policy"] = spec
        print(json.dumps(s))
        if a.log:
            json.dump(dict(summary=s, per_day=per_day, log=log), open(a.log, "w"), default=float)


if __name__ == "__main__":
    main()
