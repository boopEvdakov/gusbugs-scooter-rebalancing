"""Rebalancing policies.

SmartPolicy combines course algorithms:
  * DemandModel (MLP, Week 13)            - HOW MANY rides will start in each zone in the next slot
  * PheromoneFlowMap (ACO idea, Week 11)  - WHERE those rides go: every completed trip is an
                                            "ant" that deposits pheromone on edge origin->dest,
                                            pheromone evaporates every night (old patterns fade)
  * usage fitness + rank selection (GA, Week 9) - which scooters to move: the ones that ride least
  * Gaussian "small step" (ES mutation, Week 9) - move them a little, to NEARBY deficit zones
  * population split exploit / explore    - explorers placed by UCB1 (MCTS, Week 7)
  * exploration schedule like SA temperature (Week 6): high during week 1, then cooling,
    with a "reheat" when the network's error suddenly jumps (the city changed).
"""
import math

import numpy as np

from city import SLOT_HOURS, effective_dow, slot_of


class PheromoneFlowMap:
    def __init__(self, Z, rho=0.25, Q=1.0, tau0=0.02):
        self.rho, self.Q = rho, Q
        self.tau = np.full((4, 2, Z, Z), tau0)       # slot x (weekday/weekend) x O x D

    def update(self, day, slots, o, d, hours):
        """tau <- (1 - rho) tau + sum_k dtau_k (Ant System update, ants = riders)."""
        self.tau *= (1 - self.rho)
        wk = np.array([effective_dow(day, h) in (5, 6) for h in hours], int)
        np.add.at(self.tau, (slots, wk, o, d), self.Q)

    def dest_distribution(self, slot, weekend):
        t = self.tau[slot, int(weekend)]
        return t / t.sum(1, keepdims=True)

    def corridors(self, slot, weekend, k=25):
        t = self.tau[slot, int(weekend)]
        flat = np.argsort(t, axis=None)[::-1][:k]
        o, d = np.unravel_index(flat, t.shape)
        return o, d, t[o, d]


class ZoneUCB:
    """UCB1 over zones per slot: reward = trips per hour when a scooter was present."""

    def __init__(self, Z, c=1.0, decay=0.9):
        self.n = np.zeros((4, Z))
        self.w = np.zeros((4, Z))
        self.c, self.decay = c, decay

    def update(self, obs, supply):
        self.n *= self.decay
        self.w *= self.decay
        for h in range(24):
            s = slot_of(h)
            has = supply[h] > 0
            self.n[s] += has
            self.w[s] += obs[h] * has

    def scores(self, slot):
        n, w = self.n[slot], self.w[slot]
        mean = w / np.maximum(n, 1e-9)
        mean = mean / (mean.max() + 1e-9)                        # rewards in [0, 1]
        bonus = self.c * np.sqrt(np.log(n.sum() + 2) / (n + 1))
        return mean + bonus


class Policy:
    name = "base"
    op_hours = ()

    def deploy(self, sim, day, ids):
        return sim.collected_from[ids]

    def plan(self, sim, day, hour):
        return {}

    def end_of_day(self, sim, day):
        pass


def allocate(n, weights):
    """Split n items proportionally to weights (largest remainder)."""
    w = np.maximum(weights, 0)
    if n <= 0 or w.sum() <= 0:
        return np.zeros(len(w), int)
    x = n * w / w.sum()
    k = np.floor(x).astype(int)
    rest = n - k.sum()
    if rest > 0:
        k[np.argsort(x - k)[::-1][:rest]] += 1
    return k


def batch_stops(k, min_batch=3):
    """Move scooters from zones that would get fewer than min_batch to the zones that
    already get the most, so a van stop is always worth it (keeps the total)."""
    k = k.copy()
    small = (k > 0) & (k < min_batch)
    freed = int(k[small].sum())
    k[small] = 0
    if k.sum() == 0:
        return k
    big = np.argsort(-k)
    i = 0
    while freed > 0:
        k[big[i % max(1, (k > 0).sum())]] += 1
        freed -= 1
        i += 1
    return k


class NoRebalance(Policy):
    """Charge scooters overnight and return them where they were picked up."""
    name = "no rebalancing"


class StaticMapPolicy(Policy):
    """Fixed morning layout from the map: charged scooters go to zones in proportion to
    their POI density (no learning, no time of day)."""
    name = "static map layout"

    def deploy(self, sim, day, ids):
        field = (~sim.charging) & (sim.battery >= 15)
        cur = np.bincount(sim.pos[field], minlength=sim.city.Z)
        ideal = sim.city.feat.sum(1)
        ideal = ideal / ideal.sum() * (field.sum() + len(ids))
        k = batch_stops(allocate(len(ids), np.maximum(ideal - cur, 0) + 1e-6), min_batch=3)
        return np.repeat(np.arange(sim.city.Z), k)


class StaticPolicy(Policy):
    """Naive 'data-driven' heuristic: put charged scooters where trips were OBSERVED on
    average. Trips are only observed where scooters stood (censoring), so this policy
    feeds on its own decisions and collapses into a few zones."""
    name = "naive history (censored)"

    def deploy(self, sim, day, ids):
        hist = sim.obs[:day].sum((0, 1)).astype(float)
        if hist.sum() == 0:
            hist = sim.city.feat.sum(1)
        k = batch_stops(allocate(len(ids), hist), min_batch=3)
        return np.repeat(np.arange(sim.city.Z), k)


class SmartPolicy(Policy):
    op_hours = (6, 10, 17, 21)

    def __init__(self, city, model, explore=True, eps_start=0.30, eps_min=0.04,
                 cooling=0.80, warm_days=7, reheat=1.6, k_cov=1.4, ucb_c=1.0,
                 sigma_km=1.5, budget=None, name=None, seed=0):
        self.city, self.model = city, model
        self.explore = explore
        self.eps_start, self.eps_min, self.cooling = eps_start, eps_min, cooling
        self.warm_days, self.reheat_ratio = warm_days, reheat
        self.eps = eps_start if explore else 0.0
        self.k_cov, self.sigma = k_cov, sigma_km
        self.flow = PheromoneFlowMap(city.Z)
        self.ucb = ZoneUCB(city.Z, c=ucb_c)
        self.budget = budget or {6: 120, 10: 60, 17: 60, 21: 40}
        self.rng = np.random.default_rng(seed)
        self.name = name or ("smart (NN+ACO+UCB)" if explore else "smart, no exploration")
        self.err_hist = []
        self.surprise_hist = []
        self.eps_hist = []
        self.reheats = []

    # ---------------------------------------------------------------- targets
    def _expected_departures(self, sim, day, hours):
        if self.model.trained:
            return self.model.predict(day, hours).sum(1)
        # before the first training night: prior from the map (POI density)
        return sim.city.feat.sum(1) * len(hours) * 0.4

    def targets(self, sim, day, hours, n_avail):
        slot = slot_of(hours[0])
        weekend = effective_dow(day, hours[0]) in (5, 6)
        dep = self._expected_departures(sim, day, hours)               # NN: how many
        arr = dep @ self.flow.dest_distribution(slot, weekend)          # ACO: where to
        need = self.k_cov * np.maximum(dep - 0.5 * arr, 0.25 * dep)
        if need.sum() > n_avail:
            need *= n_avail / need.sum()
        return need

    # ---------------------------------------------------------------- explorers
    def _explore_zones(self, slot, n):
        s = (sum(self.ucb.scores(k) for k in range(4)) / 4) if slot is None else self.ucb.scores(slot)
        return np.argsort(s)[::-1][:n]

    def deploy(self, sim, day, ids):
        Z = self.city.Z
        sim.role[:] = 0
        n_exp = min(len(ids), int(round(self.eps * sim.N)))
        perm = self.rng.permutation(ids)
        explorers, workers = perm[:n_exp], perm[n_exp:]
        out = dict()
        if n_exp:
            sim.role[explorers] = 1
            # explorers: one or two per most "uncertain/promising" zone (UCB1)
            zones = self._explore_zones(None, max(1, n_exp // 3 + 1))     # 3 per zone
            for i, sc in enumerate(explorers):
                out[sc] = zones[i % len(zones)]
        field = (~sim.charging) & (sim.battery >= 15)
        cur = np.bincount(sim.pos[field], minlength=Z)
        need = self.targets(sim, day, SLOT_HOURS[0], field.sum() + len(workers))
        k = allocate(len(workers), np.maximum(need - cur, 0) + 0.05 * need + 1e-6)
        k = batch_stops(k, min_batch=3)                 # fewer, fuller van stops
        for sc, z in zip(workers, np.repeat(np.arange(Z), k)):
            out[sc] = z
        return np.array([out.get(i, sim.collected_from[i]) for i in ids])

    # ---------------------------------------------------------------- moves
    def plan(self, sim, day, hour):
        """Returns (pick, drop) for the van router:
        pick[z] = scooters that may be taken from surplus zone z, ordered by rank selection
                  (the less a scooter is ridden - low usage fitness - the earlier it goes)
        drop[z] = scooters wanted in deficit zone z, weighted to stay NEAR the surplus
                  (ES-style small Gaussian step: w ~ exp(-d^2 / 2 sigma^2))."""
        Z, D = self.city.Z, self.city.road_km
        if hour == 21 and effective_dow(day, 23) not in (4, 5):
            return None                                   # night moves only on Fri/Sat
        hours = SLOT_HOURS[slot_of(hour)] if hour != 21 else [22, 23, 0, 1]
        budget = self.budget[hour]
        avail = sim.available_mask()
        workers = avail & (sim.role == 0)
        cur = np.bincount(sim.pos[workers], minlength=Z)
        need = self.targets(sim, day, hours, cur.sum())
        surplus = np.floor(cur - need).astype(int)
        deficit = np.maximum(need - cur, 0)
        if surplus.max() <= 0 or deficit.sum() < 1:
            return None

        cand = np.flatnonzero(workers & (sim.battery > 30) & (surplus[sim.pos] > 0))
        if not len(cand):
            return None
        ranks = np.empty(len(cand))
        ranks[np.argsort(-sim.fitness[cand])] = np.arange(1, len(cand) + 1)
        order = self.rng.choice(cand, size=len(cand), replace=False, p=ranks / ranks.sum())
        pick, left = {}, surplus.copy()
        n_pick = 0
        for sc in order:
            z = sim.pos[sc]
            if left[z] > 0 and n_pick < budget:
                pick.setdefault(z, []).append(sc)
                left[z] -= 1
                n_pick += 1
        src = np.array(list(pick.keys()))
        w_src = np.array([len(v) for v in pick.values()], float)
        near = (w_src[:, None] * np.exp(-D[src] ** 2 / (2 * self.sigma ** 2))).sum(0) / w_src.sum()
        w = deficit * (0.1 + near)
        drop = np.minimum(allocate(min(n_pick, int(deficit.sum())), w), np.ceil(deficit)).astype(int)
        return pick, batch_stops(drop, min_batch=2)

    # ---------------------------------------------------------------- learning
    def end_of_day(self, sim, day):
        s, o, d = sim.slot_of_trips(day)
        self.flow.update(day, s, o, d, sim.trips[day][:, 0])
        self.ucb.update(sim.obs[day], sim.supply[day])
        surprise = None
        if self.model.trained:                            # per-zone surprise BEFORE retrain
            P = self.model.predict(day, list(range(24)))  # (Z, 24)
            has = (sim.supply[day] > 0).T
            o = (sim.obs[day].T * has).sum(1)
            pz = (P * has).sum(1)
            surprise = float(np.max((o - pz) / np.sqrt(pz + 1.0)))
            self.surprise_hist.append((day, surprise))
        self.model.add_day(day, sim.obs[day], sim.supply[day])
        err = self.model.last_day_error()                 # error on today BEFORE retrain
        self.model.train(epochs=60 if not self.model.trained else 12)
        if err is not None:
            self.err_hist.append((day, err))
        self.eps_hist.append((day, self.eps))
        if not self.explore:
            return
        # exploration schedule (SA-like): keep it hot for warm_days, then cool down
        if day + 1 < self.warm_days:
            self.eps = self.eps_start
        else:
            self.eps = max(self.eps_min, self.eps * self.cooling)
        # reheat: the network suddenly predicts much worse than usual -> explore more
        # (a zone suddenly gives far more rides than the network expected)
        recent = [s for _, s in self.surprise_hist[-8:-1]]
        if (surprise is not None and len(recent) >= 4 and day >= self.warm_days
                and surprise > max(4.0, self.reheat_ratio * np.median(recent))):
            self.eps = min(self.eps_start, max(self.eps * 2.5, 0.15))
            self.reheats.append(day)
