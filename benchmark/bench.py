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
import importlib
import json
import sys
import time

import numpy as np

CREW_HANDLING = {1: 1.0, 2: 0.6}      # loading time factor: two people load faster
CREW_STOP = {1: 1.0, 2: 0.75}         # parking / walking to the scooters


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
        self.base_D = self.D
        self._overrides = {}
        self.closed = np.zeros(self.Z, bool)
        self.active_events = []

    def set_day(self, day):
        """Apply the city's announced events for this day: road closures change the van road
        network, construction sites close zones (no rides from them, no parking in them)."""
        self.active_events = [e for e in self.events if e["start_day"] <= day <= e["end_day"]]
        self.closed[:] = False
        D = self.base_D
        for i, e in enumerate(self.events):
            if e in self.active_events and e["type"] == "road_closure":
                if i not in self._overrides:
                    self._overrides[i] = np.array(e["road_km"], float)
                D = np.maximum(D, self._overrides[i])
            if e in self.active_events and e["type"] == "construction":
                self.closed[e["zones"]] = True
        self.D = D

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
    def run_op(self, op, routes, hour):
        """Validate and execute the routes of one operation. A van whose route breaks a
        hard constraint is rejected as a whole (nothing it does happens)."""
        V, E = self.vans, self.sc.get("economics", {})
        cap, speed = V["capacity"], V["speed_kmh"]
        crew = int(op.get("crew", V.get("crew", 1)))
        pools = {d: [int(i) for i in np.flatnonzero(self.charging & (self.pos == d))] for d in self.depots} \
            if op["name"] == "deploy" else {d: [] for d in self.depots}
        res = dict(km=0.0, violations=[], moved=0, vans_used=0, routes=[], shift_min=op["shift_min"], shift_cost=0.0)
        taken = set()
        caps = self.quiet_caps(hour)
        parked = self.parked()
        for v, route in enumerate(routes or []):
            dep, stops = (int(route.get("depot", self.depot)), route.get("stops", [])) if isinstance(route, dict) \
                else (self.depot, route)
            if v >= op["vans"]:
                res["violations"].append(f"van {v}: only {op['vans']} vans available")
                continue
            if dep not in self.depots:
                res["violations"].append(f"van {v}: {dep} is not a depot")
                continue
            ok, why, plan = self._simulate_van(op, stops, pools[dep], taken, cap, speed, dep, crew, caps, parked)
            if not ok:
                res["violations"].append(f"van {v}: {why}")
                continue
            for i, z in plan["moves"]:                      # commit
                parked[self.pos[i]] -= 0 if self.charging[i] else 1
                self.pos[i] = z
                parked[z] += 1
                if op["name"] == "deploy":
                    self.charging[i] = False
                if i in pools[dep]:
                    pools[dep].remove(i)
            taken |= plan["touched"]
            res["km"] += plan["km"]
            res["moved"] += len(plan["moves"])
            res["vans_used"] += 1
            res["shift_cost"] += E.get("van_per_shift", 1500) + (crew - 1) * E.get("crew_extra_per_shift", 1000)
            res["routes"].append(dict(depot=dep, events=plan["events"]) if len(self.depots) > 1 else plan["events"])
        if op["name"] == "deploy":                # charged scooters not delivered stay at their depot
            for d, pool in pools.items():
                for i in pool:
                    self.charging[i] = False
        return res

    def _simulate_van(self, op, stops, pool, taken, cap, speed, depot, crew, caps, parked):
        V, D = self.vans, self.D
        per = V["per_scooter_min"] * CREW_HANDLING.get(crew, 0.6)
        stop_min = V["stop_min"] * CREW_STOP.get(crew, 0.75)
        cur, t, km = depot, 0.0, 0.0
        pool = list(pool)
        onboard, moves, touched, events = [], [], set(), []
        dropped = {}
        if op["name"] == "deploy":
            onboard = pool[:cap]
            del pool[:cap]
        for st in stops:
            z = int(st["zone"])
            if not 0 <= z < self.Z:
                return False, f"unknown zone {z}", None
            km += D[cur, z]
            t += D[cur, z] / speed * 60 + (stop_min if ("pick" in st or "drop" in st) else 0.0)
            if st.get("reload"):
                if z != depot or op["name"] != "deploy":
                    return False, "reload only at the van's own depot during deploy", None
                k = min(cap - len(onboard), len(pool))
                onboard += pool[:k]
                del pool[:k]
                t += V["reload_min"]
                events.append([z, 0])
            if "pick" in st:
                if op["name"] == "deploy":
                    return False, "no picks during deploy", None
                ids = [int(i) for i in st["pick"]]
                for i in ids:                          # picks ARE allowed in closed zones (rescue)
                    if not 0 <= i < self.N or self.pos[i] != z or self.charging[i] or i in touched or i in onboard:
                        return False, f"scooter {i} cannot be picked at zone {z}", None
                if len(onboard) + len(ids) > cap:
                    return False, f"capacity {cap} exceeded at zone {z}", None
                onboard += ids
                touched |= set(ids)
                dropped[z] = dropped.get(z, 0) - len(ids)
                t += per * len(ids)
                events.append([z, len(ids)])
            if "drop" in st:
                k = int(st["drop"])
                if k > 0 and self.closed[z] and z not in self.depots:
                    return False, f"zone {z} is closed (construction): no parking", None
                if k > 0 and z in caps and parked[z] + dropped.get(z, 0) + k > caps[z]:
                    return False, f"zone {z} is a quiet zone now (limit {caps[z]} scooters)", None
                if k < 0 or k > len(onboard):
                    return False, f"drop {k} with only {len(onboard)} on board at zone {z}", None
                for _ in range(k):
                    moves.append((onboard.pop(0), z))
                dropped[z] = dropped.get(z, 0) + k
                t += per * k
                events.append([z, -k])
            cur = z
        km += D[cur, depot]
        t += D[cur, depot] / speed * 60
        if t > op["shift_min"] + 1e-6:
            return False, f"shift {t:.0f} min > {op['shift_min']} min", None
        if op["name"] != "deploy":                          # leftovers go back to the depot
            for i in onboard:                               # (deploy: they stay in the charged pool)
                moves.append((i, depot))
        return True, "", dict(km=km, moves=moves, touched=touched | {i for i, _ in moves}, events=events)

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


# ============================================================================ observation
def observation(world, sc, day, hour, last_trips):
    cal = sc["calendar"][day]
    return dict(day=day, hour=hour, date=cal["date"], dow=cal["dow"], day_kind=cal["kind"],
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
        for stops in _single_depot_routes(V, D, d, dict(todo), nv, op["shift_min"]):
            routes.append(stops if len(depots) == 1 else {"depot": d, "stops": stops})
    return routes


def _single_depot_routes(V, D, depot, todo, n_vans, shift):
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
                tt = D[cur, depot] / V["speed_kmh"] * 60 + V["reload_min"]
                if t + tt + D[depot, z] / V["speed_kmh"] * 60 > shift:
                    break
                stops.append({"zone": depot, "reload": True})
                t += tt
                cur = depot
                load = min(cap, stock)
                stock -= load
            k = min(load, todo[z])
            tt = D[cur, z] / V["speed_kmh"] * 60 + V["stop_min"] + V["per_scooter_min"] * k
            if t + tt + D[z, depot] / V["speed_kmh"] * 60 > shift:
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


BASELINES = {"NoRebalance": NoRebalance, "StaticMapLayout": StaticMapLayout}


# ============================================================================ runner
# what a policy may see at night (P1): no hidden requests, no lost clients
POLICY_LOG_KEYS = ("day", "trips", "supply", "left", "depot", "closed", "events", "ops", "complaints")


def public_scenario(sc):
    """What a policy gets at reset: the scenario without the hidden 'truth' block. Of the complaints, only the
    undated ones (history the dispatcher already had before day 0) are included; a dated complaint is an
    observation and reaches the policy once, in the nightly report of its day."""
    out = {k: v for k, v in sc.items() if k not in ("truth", "feedback")}
    out["feedback_history"] = [f for f in sc.get("feedback", []) if f.get("day") is None]
    return out


def evaluate(sc, policy, log_days=(), verbose=True):
    world = World(sc)
    policy.reset(public_scenario(sc))
    ops_by_hour = {}
    for op in sc["vans"]["operations"]:
        ops_by_hour.setdefault(op["hour"], []).append(op)
    reqs = sc["truth"]["requests"]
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
                r = world.run_op(op, routes, h)
                km += r["km"]
                shift_cost += r["shift_cost"]
                viol += len(r["violations"])
                vans_used += r["vans_used"]
                hour_ops.append(dict(op=op["name"], km=round(r["km"], 2), routes=r["routes"],
                                     violations=r["violations"]))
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
    return dict(scenario=sc["name"], seed=sc.get("seed"), days=days, requests=req, served=served, served_rate=round(rate, 4),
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
