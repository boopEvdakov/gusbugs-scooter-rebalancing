"""Our agent (../scooter_ai: MLP demand + adaptive ACO pheromones + UCB exploration +
GA van routing with hard constraints) wrapped into the benchmark policy API.

    python bench.py scenarios/medium.json --policy scooter_ai_policy:SmartAgent

The agent only sees the observations the evaluator gives it (no 'truth' block).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scooter_ai"))
from city import City, slot_of                       # noqa: E402
from demand_nn import DemandModel                    # noqa: E402
from planner import SmartPolicy                      # noqa: E402
from routing import OPTIMIZERS, VanProblem           # noqa: E402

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
    method = "GA+PMX"

    def reset(self, scenario):
        self.sc = scenario
        self.city = City()
        assert self.city.Z == len(scenario["city"]["zones"]), "scenario city differs from scooter_ai city"
        self.D = np.array(scenario["city"]["road_km"])
        self.depot = scenario["city"]["depot"]
        self.cap = scenario["vans"]["capacity"]
        self.m = Mirror(self.city, scenario["fleet"]["n_scooters"], scenario["days"])
        self.pol = SmartPolicy(self.city, DemandModel(self.city))
        self.rng = np.random.default_rng(0)

    # ------------------------------------------------------------ routing helpers
    def _solve(self, prob):
        if prob.n == 0:
            return []
        perm = np.arange(prob.n) if prob.n <= 2 else OPTIMIZERS[self.method](prob, self.rng)[0]
        return prob.decode(perm)[0]

    def deploy(self, obs, charged_ids, op):
        self.m.sync(obs)
        targets = np.asarray(self.pol.deploy(self.m, obs["day"], charged_ids))
        counts = np.bincount(targets, minlength=self.city.Z)
        tasks = []
        for z in np.flatnonzero(counts):
            q = int(counts[z])
            while q > 0:
                tasks.append((int(z), min(q, self.cap)))
                q -= self.cap
        prob = VanProblem(self.D, self.depot, tasks, self.cap, op["vans"], op["shift_min"], "depot")
        out = []
        for route in self._solve(prob):
            stops = []
            for z, q in route[1:-1]:
                stops.append({"zone": int(z), "reload": True} if z == self.depot and q == 0
                             else {"zone": int(z), "drop": int(q)})
            out.append(stops)
        return out

    def plan(self, obs, op):
        self.m.sync(obs)
        plan = self.pol.plan(self.m, obs["day"], op["hour"])
        if plan is None:
            return []
        pick, drop = plan
        pick_cnt = np.zeros(self.city.Z, int)
        for z, ids in pick.items():
            pick_cnt[z] = len(ids)
        tasks = [(int(z), int(pick_cnt[z])) for z in np.flatnonzero(pick_cnt)] + \
                [(int(z), -int(drop[z])) for z in np.flatnonzero(drop)]
        prob = VanProblem(self.D, self.depot, tasks, self.cap, op["vans"], op["shift_min"], "pd")
        queues = {int(z): [int(i) for i in ids] for z, ids in pick.items()}
        out = []
        for route in self._solve(prob):
            stops = []
            for z, q in route[1:-1]:
                z, q = int(z), int(q)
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
        self.pol.end_of_day(m, d)


class SmartAgentGreedyRoutes(SmartAgent):
    """Same agent, but vans routed by the greedy nearest-neighbour heuristic (ablation)."""
    method = "greedy"
