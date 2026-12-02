"""Our agent (../scooter_ai: MLP demand + adaptive ACO pheromones + UCB exploration +
GA van routing with hard constraints) wrapped into the benchmark policy API.

    python bench.py scenarios/medium.json --policy scooter_ai_policy:SmartAgent

The agent only sees the observations the evaluator gives it (no 'truth' block).
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scooter_ai"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench                                          # noqa: E402  (road graph with traffic: Roads, Clock)
from city import City, slot_of                       # noqa: E402
from demand_nn import DemandModel                    # noqa: E402
from planner import SmartPolicy                      # noqa: E402
from routing import OPTIMIZERS, ResumeProblem, VanProblem, replan_route   # noqa: E402

CREW_HANDLING = {1: 1.0, 2: 0.6}
CREW_STOP = {1: 1.0, 2: 0.75}
FEATURES = ["nn", "aco", "explore", "sa", "events", "quiet", "bonus"]

HOUR_OF = {"morning": 6, "day": None, "night": 21}


class Mirror:
    """The bits of world state the SmartPolicy reads, rebuilt from observations only."""

    def __init__(self, city, n, days):
        Z = city.Z
        self.city, self.N = city, n
        self.pos = np.zeros(n, int)
        self.battery = np.zeros(n)
        self.charging = np.zeros(n, bool)
        self.collected_from = np.zeros(n, int)
        self.role = np.zeros(n, int)
        self.fitness = np.full(n, 30.0)
        shape = (days + 1, 24, Z)
        self.obs = np.zeros(shape, np.int32)
        self.supply = np.zeros(shape, np.int32)
        self.left = np.zeros(shape, np.int32)
        self.trips = [np.zeros((0, 3), int) for _ in range(days + 1)]

    def sync(self, obs):
        self.pos[:] = obs["scooter_zone"]
        self.battery[:] = obs["battery"]
        self.charging[:] = obs["charging"]
        self.collected_from[:] = obs["collected_from"]

    def available_mask(self):
        return (~self.charging) & (self.battery >= 15)

    def slot_of_trips(self, day):
        t = self.trips[day]
        return np.array([slot_of(h) for h in t[:, 0]], int), t[:, 1], t[:, 2]


class SmartAgent:
    method = "Sim. Annealing"            # van routes (GA+PMX, Ant System and Tabu were compared)
    event_aware = True
    params = {}                     # hyper-parameter overrides (PSO), e.g. {"k_cov": 1.6, "pre_boost": 1.3}
    policy_kwargs = {}              # constructor switches, e.g. {"explore": False}
    features = None                 # feature toggles: {"nn": 1, "aco": 0, ...} (None = all on)

    def reset(self, scenario):
        self.sc = scenario
        lay = scenario["city"].get("layout")             # a map from the editor / API
        self.city = City(layout=lay, hidden_factor=False) if lay else City()
        assert self.city.Z == len(scenario["city"]["zones"]), "scenario city differs from scooter_ai city"
        self.D = np.array(scenario["city"]["road_km"])
        self.depot = scenario["city"]["depot"]
        self.cap = scenario["vans"]["capacity"]
        self.m = Mirror(self.city, scenario["fleet"]["n_scooters"], scenario["days"])
        kw = dict(self.policy_kwargs)
        if self.features is not None:               # feature toggles (for the "constructor" experiment)
            F = {k: bool(self.features.get(k, 1)) for k in FEATURES}
            kw.update(use_nn=F["nn"], use_aco=F["aco"], explore=F["explore"], quiet_aware=F["quiet"],
                      incentives=F["bonus"])
            self.event_aware = F["events"]
            self.method = "Sim. Annealing" if F["sa"] else "greedy"
        self.pol = SmartPolicy(self.city, DemandModel(self.city), event_aware=self.event_aware, **kw)
        self.pol.quiet = list(scenario.get("sensitive", []))
        if self.pol.use_feedback:                        # complaints known before the start (no date)
            self.pol.add_complaints([dict(f, hour=int(f.get("hour", 12))) for f in scenario.get("feedback_history", [])])
        self.depots = [int(d) for d in scenario["city"].get("depots", [scenario["city"]["depot"]])]
        V = scenario["vans"]
        self.V = V
        for k, v in self.params.items():
            if k == "pre_boost" and self.pol.rules:
                self.pol.rules.pre_boost = v
            else:
                setattr(self.pol, k, v)
        n = scenario["fleet"]["n_scooters"]                # van budget (scooters moved per op) ~ fleet size
        self.pol.budget = {h: max(4, int(round(b * n / 350))) for h, b in self.pol.budget.items()}
        self.rng = np.random.default_rng(0)
        self.base_D = self.D
        self.roads = bench.Roads(scenario)
        self.blocked = []
        self.problems, self.last_routes, self.explorers, self.replans = {}, {}, {}, []

    def _events(self, obs):
        """Announced city events -> closed zones and today's road network for the agent."""
        self.pol.closed[:] = False
        if self.event_aware:
            self.pol.closed[np.asarray(obs["closed_zones"], int)] = True
            self.D = np.asarray(obs["road_km"])
            self.blocked = [tuple(c) for c in obs.get("blocked_cells", [])]
        else:
            self.D = self.base_D
            self.blocked = []
        self.pol.D = self.D

    def _clock(self, op):
        """Travel times by the time of day (traffic) on today's network, for a van leaving at op["hour"]."""
        return bench.Clock(self.roads, op["hour"], self.blocked)

    def on_hour(self, obs):
        m = obs["scooter_zone"][(self.m.role == 1) & obs["available"]]
        self.explorers[(obs["day"], obs["hour"])] = np.bincount(m, minlength=self.city.Z)

    # ------------------------------------------------------------ routing helpers
    def _solve(self, prob, op="op"):
        if prob.n == 0:
            return []
        if op not in self.problems or prob.n > self.problems[op].n:
            self.problems[op] = prob                     # keep the biggest instance for the routing benchmark
        perm = np.arange(prob.n) if prob.n <= 2 else OPTIMIZERS[self.method](prob, self.rng)[0]
        routes = prob.decode(perm)[0]
        self.last_routes[op] = routes
        return routes

    # ------------------------------------------------------------ fleet helpers
    def _timing(self, op):
        crew = int(op.get("crew", self.V.get("crew", 1)))
        return dict(stop_min=self.V["stop_min"] * CREW_STOP.get(crew, 0.75),
                    per_scooter_min=self.V["per_scooter_min"] * CREW_HANDLING.get(crew, 0.6),
                    reload_min=self.V["reload_min"])

    def _split_vans(self, load, n_vans):
        """Vans per depot proportional to its work (at least one where there is work)."""
        tot = sum(load.values()) or 1
        out, left = {}, n_vans
        for d in sorted(load, key=lambda x: -load[x]):
            if load[d] <= 0 or left <= 0:
                continue
            k = max(1, min(left, round(n_vans * load[d] / tot)))
            out[d] = k
            left -= k
        return out

    def _trim_quiet(self, obs, counts):
        """Never plan more drops into a quiet zone than its limit allows right now (all scooters
        standing there count, also discharged ones); the excess goes to the nearest allowed zone."""
        counts = np.array(counts, int).copy()
        if self.event_aware and len(obs["closed_zones"]):     # fenced blocks: nobody may park there
            closed = set(int(z) for z in obs["closed_zones"])
            open_z = [z for z in range(self.city.Z) if z not in closed]
            for z in closed:
                if counts[z] > 0:
                    counts[min(open_z, key=lambda x: self.D[z, x])] += counts[z]
                    counts[z] = 0
        caps = obs.get("quiet_now", {}) if self.pol.quiet_aware else {}
        if not caps:
            return counts
        parked = np.bincount(obs["scooter_zone"][~obs["charging"]], minlength=self.city.Z)
        closed = set(int(z) for z in obs["closed_zones"])
        ok = [z for z in range(self.city.Z) if z not in caps and z not in closed]
        for z, cap in caps.items():
            allow = max(0, cap - parked[z])
            if counts[z] > allow:
                extra = counts[z] - allow
                counts[z] = allow
                counts[min(ok, key=lambda x: self.D[z, x])] += extra
        return counts

    def _wrap(self, d, stops):
        return stops if len(self.depots) == 1 else {"depot": d, "stops": stops}

    def deploy(self, obs, charged_ids, op):
        self.m.sync(obs)
        self._events(obs)
        targets = np.asarray(self.pol.deploy(self.m, obs["day"], charged_ids))
        cnt = self._trim_quiet(obs, np.bincount(targets, minlength=self.city.Z))
        targets = np.repeat(np.arange(self.city.Z), cnt)
        # each depot can only send the charged scooters that stand at it
        pool = {d: int(sum(obs["scooter_zone"][i] == d for i in charged_ids)) for d in self.depots}
        want = {d: {} for d in self.depots}
        for z in sorted(targets.tolist(), key=lambda z: min(self.D[d, z] for d in self.depots)):
            cand = [d for d in self.depots if pool[d] > 0] or self.depots
            d = min(cand, key=lambda x: self.D[x, z])
            want[d][z] = want[d].get(z, 0) + 1
            pool[d] -= 1
        vans = self._split_vans({d: sum(w.values()) for d, w in want.items()}, op["vans"])
        out = []
        for d, nv in vans.items():
            tasks = []
            for z, q in want[d].items():
                while q > 0:
                    tasks.append((int(z), min(q, self.cap)))
                    q -= self.cap
            prob = VanProblem(self.D, d, tasks, self.cap, nv, op["shift_min"], "depot", clock=self._clock(op),
                              **self._timing(op))
            for route in self._solve(prob, op["name"]):
                stops = [{"zone": int(z), "reload": True} if z == d and q == 0 else {"zone": int(z), "drop": int(q)}
                         for z, q in route[1:-1]]
                out.append(self._wrap(d, stops))
        return out

    def incentives(self, obs):
        if not self.pol.incentives_on:
            return {}
        self.m.sync(obs)
        self._events(obs)
        return self.pol.bonus_zones(self.m, obs["day"], obs["hour"])

    def plan(self, obs, op):
        self.m.sync(obs)
        self._events(obs)
        plan = self.pol.plan(self.m, obs["day"], op.get("for_hour", op["hour"]))   # prepare the next slot
        if plan is None:
            return []
        pick, drop = plan
        drop = self._trim_quiet(obs, drop)
        pick_cnt = np.zeros(self.city.Z, int)
        for z, ids in pick.items():
            pick_cnt[z] = len(ids)
        tasks = [(int(z), int(pick_cnt[z])) for z in np.flatnonzero(pick_cnt)] + \
                [(int(z), -int(drop[z])) for z in np.flatnonzero(drop)]
        near = lambda z: min(self.depots, key=lambda d: self.D[d, z])
        groups = {d: [t for t in tasks if near(t[0]) == d] for d in self.depots}
        vans = self._split_vans({d: len(g) for d, g in groups.items()}, op["vans"])
        queues = {int(z): [int(i) for i in ids] for z, ids in pick.items()}
        caps = obs.get("quiet_now", {}) if self.pol.quiet_aware else {}
        parked = np.bincount(obs["scooter_zone"][~obs["charging"]], minlength=self.city.Z)
        room = {int(z): max(0, c - parked[z]) for z, c in caps.items()}       # shared by all vans
        out = []
        for d, nv in vans.items():
            prob = VanProblem(self.D, d, groups[d], self.cap, nv, op["shift_min"], "pd", clock=self._clock(op),
                              **self._timing(op))
            for stops in self._pd_stops(prob, op, queues, room):
                out.append(self._wrap(d, stops))
        return out

    def replan(self, obs, vans, op):
        """An accident blocked roads while the vans are driving. For every van: A*/UCS distances on the
        new road graph, then re-sequence its remaining stops from where it is now (exact search for short
        remainders, simulated annealing otherwise); unreachable stops and stops that no longer fit the shift
        are dropped."""
        clock = bench.Clock(self.roads, op["hour"], [tuple(c) for c in obs["blocked_cells"]])
        t = self._timing(op)
        # live mode (night_boost): at night there is more time to think, so annealing gets 3x more iterations
        night = op["name"] in ("deploy", "night") or not 7 <= op["hour"] < 22
        iters = 3600 if getattr(self, "night_boost", False) and night else 1200
        out = []
        for v in vans:
            if not v["remaining"]:
                out.append([])
                continue
            prob = ResumeProblem(clock, v["depot"], v["zone"], v["minute"], v["onboard"], self.cap, op["shift_min"],
                                 v["remaining"], op["name"] == "deploy", **t)
            t0 = time.perf_counter()
            new = replan_route(prob, self.rng, iters=iters)
            self.replans.append(dict(day=obs["day"], hour=op["hour"], minute=v["minute"], van=v["van"],
                                     before=v["remaining"], after=new, stops=prob.n,
                                     method="exact search" if prob.n <= 6 else f"SA {iters} iterations",
                                     seconds=round(time.perf_counter() - t0, 3)))
            out.append(new)
        return out

    def _pd_stops(self, prob, op, queues, room=None):
        room = room if room is not None else {}
        out = []
        for route in self._solve(prob, op["name"]):
            stops = []
            for z, q in route[1:-1]:
                z, q = int(z), int(q)
                if q < 0 and self.pol.closed[z]:            # no parking at a fenced block (pick-ups are fine);
                    continue                                 # what stays on board returns to the depot
                if q < 0 and z in room:                      # quiet zone: never above its limit
                    k = min(-q, room[z])
                    room[z] -= k
                    if k == 0:
                        continue
                    q = -k
                st = {"zone": z, "pick": [queues[z].pop(0) for _ in range(q)]} if q > 0 else {"zone": z, "drop": -q}
                if stops and stops[-1]["zone"] == z and "drop" in st:   # leftover unload at the last stop
                    stops[-1]["drop"] = stops[-1].get("drop", 0) + st["drop"]
                else:
                    stops.append(st)
            out.append(stops)
        return out

    def end_of_day(self, day_log):
        d, m = day_log["day"], self.m
        trips = day_log["trips"]
        for t in trips:
            m.obs[d, t["hour"], t["origin"]] += 1
        m.supply[d] = np.array(day_log["supply"])
        m.left[d] = np.array(day_log["left"])
        m.trips[d] = np.array([[t["hour"], t["origin"], t["dest"]] for t in trips], int).reshape(-1, 3)
        ride = np.zeros(m.N)
        for t in trips:
            ride[t["scooter"]] += t["minutes"]
        m.fitness = 0.7 * m.fitness + 0.3 * ride
        if self.pol.use_feedback:
            self.pol.add_complaints(day_log.get("complaints", []))
        self.pol.temp_zones[:] = False                   # zones hit by temporary events today
        for e in day_log.get("events", []):
            if e.get("temporary") and e["type"] in ("construction", "concert"):
                self.pol.temp_zones[e["zones"]] = True
        self.pol.end_of_day(m, d)


class SmartAgentGreedyRoutes(SmartAgent):
    """Same agent, but vans routed by the greedy nearest-neighbour heuristic (ablation)."""
    method = "greedy"


class SmartAgentNoEvents(SmartAgent):
    """Same agent, but it ignores the city's event announcements (ablation): plans on the
    usual road network, may send scooters into fenced zones and learns from disturbed days."""
    event_aware = False


class SmartAgentNoReplan(SmartAgent):
    """Same agent, but after an unannounced road incident the vans keep their original stop order
    (the evaluator still routes them around the blocked road) - shows what re-planning is worth."""

    def replan(self, obs, vans, op):
        return None
