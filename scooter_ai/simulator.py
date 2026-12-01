"""Hour-by-hour simulation of a scooter-sharing day.

The operator only sees what a real operator sees: completed trips, where scooters
stood, how long each scooter was ridden. Lost demand (a client opened the app and
found no scooter nearby) is recorded only as ground truth for evaluation, which is
exactly why exploration is needed: demand in a zone without scooters is invisible.
"""
import numpy as np

from city import slot_of

MIN_BATTERY = 15       # below this a scooter cannot be rented
COLLECT_BELOW = 40     # at 23:00 vans collect scooters below this level for charging


class Simulator:
    def __init__(self, city, router, n_scooters=450, seed=1, max_days=40):
        self.city = city
        self.router = router
        self.seed = seed
        rng = np.random.default_rng(seed)
        Z = city.Z
        self.N = n_scooters
        p = city.feat[:, 0] / city.feat[:, 0].sum()          # start near homes
        self.pos = rng.choice(Z, n_scooters, p=p)
        self.battery = rng.uniform(50, 100, n_scooters)
        self.charging = np.zeros(n_scooters, bool)
        self.role = np.zeros(n_scooters, int)                # 0 exploit, 1 explore
        self.ride_today = np.zeros(n_scooters)
        self.fitness = np.full(n_scooters, 30.0)            # EMA of ride minutes / day
        self.collected_from = np.zeros(n_scooters, int)

        shape = (max_days, 24, Z)
        self.obs = np.zeros(shape, np.int32)       # observed trip starts
        self.supply = np.zeros(shape, np.int32)    # available scooters at hour start
        self.lost = np.zeros(shape, np.int32)      # ground truth only
        self.requests = np.zeros(shape, np.int32)  # ground truth only
        self.trips = [None] * max_days             # per day: array (hour, origin, dest)
        self.van_km = np.zeros(max_days)
        self.moves = np.zeros(max_days, int)
        self.util = np.zeros(max_days)
        self.explorers = np.zeros(max_days, int)
        self.unserved_ops = np.zeros(max_days, int)   # tasks dropped by hard constraints
        self.explorer_supply = np.zeros(shape, np.int16)   # for the demo replay
        self.at_depot = np.zeros((max_days, 24), np.int16)
        self.left = np.zeros(shape, np.int32)      # available scooters left at the END of the hour

    # ---------------------------------------------------------------- helpers
    def available_mask(self):
        return (~self.charging) & (self.battery >= MIN_BATTERY)

    def counts(self, mask=None):
        m = self.available_mask() if mask is None else mask
        return np.bincount(self.pos[m], minlength=self.city.Z)

    def apply_rebalance(self, day, plan, op="day"):
        """plan = (pick, drop): pick[z] = list of scooter ids that MAY be taken from zone z
        (in priority order), drop[z] = scooters wanted in z. Vans are routed under hard
        constraints; the simulator replays the routes, so only feasible moves happen."""
        if plan is None:
            return
        pick, drop = plan
        Z = self.city.Z
        pick_cnt = np.zeros(Z, int)
        for z, ids in pick.items():
            pick_cnt[z] = len(ids)
        if pick_cnt.sum() == 0 or drop.sum() == 0:
            return
        km, routes = self.router.pd_op(pick_cnt, drop.astype(int), op)
        self.van_km[day] += km
        queues = {z: list(ids) for z, ids in pick.items()}
        delivered = 0
        for route in routes:
            onboard = []
            for z, delta in route:
                if delta > 0:
                    for _ in range(delta):
                        onboard.append(queues[z].pop(0))
                elif delta < 0:
                    for _ in range(-delta):
                        i = onboard.pop()
                        if self.pos[i] != z:
                            delivered += 1
                        self.pos[i] = z
        self.moves[day] += delivered
        self.unserved_ops[day] += int(max(0, min(pick_cnt.sum(), drop.sum()) - delivered))

    # ---------------------------------------------------------------- one day
    def run_day(self, day, policy):
        city = self.city
        for h in range(24):
            self.router.ctx = (day, h)
            if h == 6:                                       # morning deployment
                ids = np.flatnonzero(self.charging)
                if len(ids):
                    self.battery[ids] = 100.0
                    targets = np.asarray(policy.deploy(self, day, ids))
                    want = np.bincount(targets, minlength=city.Z)
                    km, done = self.router.depot_op(want, "deploy")
                    self.van_km[day] += km
                    # scooters the vans could not deliver in the shift stay at the depot
                    left = done.copy()
                    for i, z in zip(ids, targets):
                        if left[z] > 0:
                            left[z] -= 1
                            self.pos[i] = z
                        else:
                            self.pos[i] = city.depot
                    self.charging[ids] = False
                    self.moves[day] += int(done.sum())
                    self.unserved_ops[day] += int(want.sum() - done.sum())
            if h in policy.op_hours:
                self.apply_rebalance(day, policy.plan(self, day, h),
                                     {6: "morning", 21: "night"}.get(h, "day"))
            self._demand_hour(day, h)
            if h == 23:                                      # night collection
                ids = np.flatnonzero((~self.charging) & (self.battery < COLLECT_BELOW))
                ids = ids[np.argsort(self.battery[ids])]              # emptiest first
                want = np.bincount(self.pos[ids], minlength=city.Z)
                km, done = self.router.depot_op(want, "collect")
                self.van_km[day] += km
                left = done.copy()
                for i in ids:
                    z = self.pos[i]
                    if left[z] > 0:
                        left[z] -= 1
                        self.collected_from[i] = z
                        self.charging[i] = True
        self.explorers[day] = int((self.role == 1).sum())
        self.util[day] = self.ride_today.mean()
        self.fitness = 0.7 * self.fitness + 0.3 * self.ride_today   # usage fitness
        self.ride_today[:] = 0
        policy.end_of_day(self, day)

    def _demand_hour(self, day, h):
        city = self.city
        rng_n = np.random.default_rng([self.seed, day, h, 0])   # common random numbers
        rng = np.random.default_rng([self.seed, day, h, 1])
        lam = city.origin_rates(day, h)
        n_req = rng_n.poisson(lam)
        self.requests[day, h] = n_req

        avail = np.flatnonzero(self.available_mask())
        avail = avail[np.argsort(self.battery[avail])]           # best battery last
        stock = [[] for _ in range(city.Z)]
        for i in avail:
            stock[self.pos[i]].append(i)
        self.supply[day, h] = [len(s) for s in stock]
        self.explorer_supply[day, h] = np.bincount(
            self.pos[avail[self.role[avail] == 1]], minlength=city.Z)
        self.at_depot[day, h] = int(self.charging.sum())

        P = city.dest_probs(day, h)
        trips = []
        order = np.repeat(np.arange(city.Z), n_req)
        rng.shuffle(order)
        for z in order:
            o = z
            if not stock[z]:
                # client may walk to a neighbouring cell (~300-700 m) with p = 0.5
                near = np.flatnonzero((city.euclid_km[z] < 0.75) & (city.euclid_km[z] > 0))
                near = [n for n in near if stock[n]]
                if near and rng.random() < 0.5:
                    o = max(near, key=lambda n: len(stock[n]))
                else:
                    self.lost[day, h, z] += 1
                    continue
            i = stock[o].pop()
            d = rng.choice(city.Z, p=P[z])
            km = city.euclid_km[o, d] * 1.25 + 0.2
            self.battery[i] -= 1.0 + 4.0 * km
            self.ride_today[i] += 3.0 + 4.0 * km
            self.pos[i] = d
            self.obs[day, h, o] += 1
            trips.append((h, o, d))
        self.left[day, h] = [len(s) for s in stock]
        prev = self.trips[day]
        arr = np.array(trips, int).reshape(-1, 3)
        self.trips[day] = arr if prev is None else np.vstack([prev, arr])

    # ---------------------------------------------------------------- metrics
    def day_metrics(self, day):
        req = self.requests[day].sum()
        lost = self.lost[day].sum()
        return dict(day=day, requests=int(req), served=int(req - lost), lost=int(lost),
                    served_rate=float((req - lost) / max(req, 1)),
                    van_km=float(self.van_km[day]), moves=int(self.moves[day]),
                    util_min=float(self.util[day]), explorers=int(self.explorers[day]),
                    van_unserved=int(self.unserved_ops[day]))

    def slot_of_trips(self, day):
        t = self.trips[day]
        return np.array([slot_of(h) for h in t[:, 0]], int), t[:, 1], t[:, 2]
