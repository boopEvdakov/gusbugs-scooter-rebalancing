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


# ============================================================================ world
class World:
    def __init__(self, sc):
        self.sc = sc
        c = sc["city"]
        self.Z = len(c["zones"])
        self.depot = c["depot"]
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

    def available(self):
        return (~self.charging) & (~self.busy) & (self.battery >= self.rules["min_battery"])

    def counts(self):
        return np.bincount(self.pos[self.available()], minlength=self.Z)

    # ------------------------------------------------------------------ vans
    def run_op(self, op, routes):
        """Validate and execute the routes of one operation. A van whose route breaks a
        hard constraint is rejected as a whole (nothing it does happens)."""
        V, R = self.vans, self.rules
        cap, speed = V["capacity"], V["speed_kmh"]
        pool = [int(i) for i in np.flatnonzero(self.charging)] if op["name"] == "deploy" else []
        res = dict(km=0.0, violations=[], moved=0, vans_used=0, routes=[])
        taken = set()
        for v, stops in enumerate(routes or []):
            if v >= op["vans"]:
                res["violations"].append(f"van {v}: only {op['vans']} vans available")
                continue
            ok, why, plan = self._simulate_van(op, stops, pool, taken, cap, speed)
            if not ok:
                res["violations"].append(f"van {v}: {why}")
                continue
            # commit
            for i, z in plan["moves"]:
                self.pos[i] = z
                if op["name"] == "deploy":
                    self.charging[i] = False
            for i, _ in plan["moves"]:                  # delivered ones leave the depot pool
                if i in pool:
                    pool.remove(i)
            taken |= plan["touched"]
            res["km"] += plan["km"]
            res["moved"] += len(plan["moves"])
            res["vans_used"] += 1
            res["routes"].append(plan["events"])
        if op["name"] == "deploy":                # charged scooters not delivered stay at the depot
            for i in pool:
                self.charging[i] = False
                self.pos[i] = self.depot
        return res

    def _simulate_van(self, op, stops, pool, taken, cap, speed):
        V, D, depot = self.vans, self.D, self.depot
        cur, t, km = depot, 0.0, 0.0
        pool = list(pool)
        onboard, loaded, moves, touched, events = [], [], [], set(), []
        if op["name"] == "deploy":
            onboard = pool[:cap]
            del pool[:cap]
            loaded += onboard
        for st in stops:
            z = int(st["zone"])
            if not 0 <= z < self.Z:
                return False, f"unknown zone {z}", None
            km += D[cur, z]
            t += D[cur, z] / speed * 60 + (V["stop_min"] if ("pick" in st or "drop" in st) else 0.0)
            if st.get("reload"):
                if z != depot or op["name"] != "deploy":
                    return False, "reload only at the depot during deploy", None
                k = min(cap - len(onboard), len(pool))
                onboard += pool[:k]
                loaded += pool[:k]
                del pool[:k]
                t += V["reload_min"]
                events.append([z, 0])
            if "pick" in st:
                if op["name"] == "deploy":
                    return False, "no picks during deploy", None
                ids = [int(i) for i in st["pick"]]
                for i in ids:
                    if not 0 <= i < self.N or self.pos[i] != z or self.charging[i] or i in touched or i in onboard:
                        return False, f"scooter {i} cannot be picked at zone {z}", None
                if len(onboard) + len(ids) > cap:
                    return False, f"capacity {cap} exceeded at zone {z}", None
                onboard += ids
                touched |= set(ids)
                t += V["per_scooter_min"] * len(ids)
                events.append([z, len(ids)])
            if "drop" in st:
                k = int(st["drop"])
                if k < 0 or k > len(onboard):
                    return False, f"drop {k} with only {len(onboard)} on board at zone {z}", None
                for _ in range(k):
                    moves.append((onboard.pop(0), z))
                t += V["per_scooter_min"] * k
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
    def serve_hour(self, requests):
        """requests: rows [hour, minute, zone, dest, walk]. Returns trips and lost list."""
        R = self.rules
        avail = self.available()
        stock = [[] for _ in range(self.Z)]
        order = np.flatnonzero(avail)
        order = order[np.argsort(self.battery[order], kind="stable")]       # best battery last
        for i in order:
            stock[self.pos[i]].append(int(i))
        trips, lost, outcome = [], [], []
        for _, minute, z, d, walk in requests:
            o = z
            if not stock[z]:
                cand = [n for n in self.near[z] if stock[n]] if walk else []
                if not cand:
                    lost.append((minute, z))
                    outcome.append(None)
                    continue
                o = max(cand, key=lambda n: (len(stock[n]), -n))
            i = stock[o].pop()
            km = self.euclid[o, d] * R["ride_km_factor"] + R["ride_km_offset"]
            minutes = R["ride_min_base"] + R["ride_min_per_km"] * km
            self.battery[i] -= R["battery_base"] + R["battery_per_km"] * km
            self.pos[i] = d
            self.busy[i] = True
            trips.append(dict(minute=int(minute), zone=int(z), origin=int(o), dest=int(d),
                              scooter=i, km=round(float(km), 2), minutes=round(float(minutes), 1)))
            outcome.append(trips[-1])
        left = np.array([len(s) for s in stock])
        return trips, lost, left, outcome


# ============================================================================ observation
def observation(world, sc, day, hour, last_trips):
    cal = sc["calendar"][day]
    return dict(day=day, hour=hour, date=cal["date"], dow=cal["dow"], day_kind=cal["kind"],
                scooter_zone=world.pos.copy(), battery=world.battery.copy(),
                charging=world.charging.copy(), available=world.available(),
                collected_from=world.collected_from.copy(), counts=world.counts(),
                last_hour_trips=last_trips)


# ============================================================================ baselines
class NoRebalance:
    """Charge overnight and bring every scooter back where it was collected."""

    def reset(self, scenario):
        self.sc = scenario
        self.depot = scenario["city"]["depot"]

    def deploy(self, obs, charged_ids, op):
        counts = np.bincount(obs["collected_from"][charged_ids], minlength=len(self.sc["city"]["zones"]))
        return depot_routes(self.sc, counts, op)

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
        return depot_routes(self.sc, counts, op)


def depot_routes(sc, counts, op):
    """Helper: nearest-neighbour delivery routes from the depot that respect capacity and
    shift (other teams may reuse it). counts[z] = scooters to drop in zone z."""
    V, D, depot = sc["vans"], np.array(sc["city"]["road_km"]), sc["city"]["depot"]
    cap = V["capacity"]
    todo = {int(z): int(q) for z, q in enumerate(counts) if q > 0}
    stock = sum(todo.values())                      # charged scooters still at the depot
    routes = []
    for _ in range(op["vans"]):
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
                tt = D[cur, depot] / V["speed_kmh"] * 60 + V["stop_min"] + V["reload_min"]
                if t + tt + D[depot, z] / V["speed_kmh"] * 60 > op["shift_min"]:
                    break
                stops.append({"zone": depot, "reload": True})
                t += tt
                cur = depot
                load = min(cap, stock)
                stock -= load
            k = min(load, todo[z])
            tt = D[cur, z] / V["speed_kmh"] * 60 + V["stop_min"] + V["per_scooter_min"] * k
            if t + tt + D[z, depot] / V["speed_kmh"] * 60 > op["shift_min"]:
                break
            stops.append({"zone": z, "drop": k})
            t += tt
            cur, load = z, load - k
            todo[z] -= k
            if todo[z] == 0:
                del todo[z]
        stock += load                               # whatever is left on board goes back
        routes.append(stops)
    return routes


BASELINES = {"NoRebalance": NoRebalance, "StaticMapLayout": StaticMapLayout}


# ============================================================================ runner
def evaluate(sc, policy, log_days=(), verbose=True):
    world = World(sc)
    policy.reset(sc)
    ops_by_hour = {}
    for op in sc["vans"]["operations"]:
        ops_by_hour.setdefault(op["hour"], []).append(op)
    reqs = sc["truth"]["requests"]
    per_day, log = [], {}
    t0 = time.time()
    last_trips = []
    for day in range(sc["days"]):
        day_req = np.array(reqs[day], int).reshape(-1, 5)
        dl = dict(day=day, trips=[], supply=[], left=[], lost=[], ops=[], hours=[])
        km = 0.0
        viol = 0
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
                r = world.run_op(op, routes)
                km += r["km"]
                viol += len(r["violations"])
                hour_ops.append(dict(op=op["name"], km=round(r["km"], 2), routes=r["routes"],
                                     violations=r["violations"]))
            supply = world.counts()
            rows = day_req[day_req[:, 0] == h]
            rows = rows[np.argsort(rows[:, 1], kind="stable")]
            trips, lost, left, outcome = world.serve_hour(rows)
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
                                        req=[[int(m), int(z), int(t["origin"]) if t else -1, int(d), t["minutes"] if t else 0]
                                             for (_, m, z, d, _), t in zip(rows, outcome)]))
            if h == 23:                                     # overnight charging (fixed rule)
                ids = np.flatnonzero((~world.charging) & (world.battery < world.rules["collect_below"]))
                world.collected_from[ids] = world.pos[ids]
                world.charging[ids] = True
                world.pos[ids] = world.depot
        policy.end_of_day(dl)
        n_req, n_lost = len(day_req), len(dl["lost"])
        ride_min = sum(t["minutes"] for t in dl["trips"])
        per_day.append(dict(day=day, requests=n_req, served=n_req - n_lost, lost=n_lost,
                            served_rate=(n_req - n_lost) / max(1, n_req), van_km=round(km, 1),
                            violations=viol, ride_min_per_scooter=ride_min / world.N))
        if day in log_days:
            log[day] = dl
        if verbose:
            d = per_day[-1]
            print(f"  day {day:2d} {sc['calendar'][day]['date']}  served {100 * d['served_rate']:5.1f}%  "
                  f"van km {d['van_km']:6.1f}  violations {viol}", file=sys.stderr)
    return summarize(sc, per_day, time.time() - t0), per_day, log


def summarize(sc, per_day, seconds):
    req = sum(d["requests"] for d in per_day)
    served = sum(d["served"] for d in per_day)
    days = len(per_day)
    km = sum(d["van_km"] for d in per_day) / days
    viol = sum(d["violations"] for d in per_day)
    rate = served / max(1, req)
    return dict(scenario=sc["name"], days=days, requests=req, served=served, served_rate=round(rate, 4),
                van_km_per_day=round(km, 1), violations=viol,
                ride_min_per_scooter_day=round(sum(d["ride_min_per_scooter"] for d in per_day) / days, 1),
                score=round(100 * rate - 0.02 * km - 2.0 * viol / days, 2), seconds=round(seconds, 1))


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
