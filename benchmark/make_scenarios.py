"""Generate the three benchmark scenarios (easy / medium / hard) from the city model in
../scooter_ai. The 'truth' block (ride requests, hidden demand factors, events) is what the
evaluator replays; policies never receive it.

    python make_scenarios.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scooter_ai"))
from city import TYPES, City, date_of, day_kind, effective_dow   # noqa: E402

LEVELS = {
    "easy": dict(
        description="One ordinary week. Enough scooters for the demand, demand fully explained by "
                    "the map (no hidden zone factors), no events, generous van fleet.",
        days=7, scooters=450, demand_scale=0.45, hidden_factor=False, hotspots=[], hotspot_day=None, events=[],
        ops=[("deploy", 6, 6, 300), ("morning", 6, 3, 180), ("day", 10, 3, 180), ("day", 17, 3, 180)]),
    "medium": dict(
        description="Two weeks. Hidden per-zone demand factors that the map does not explain, a new "
                    "hotspot opens on day 8, Friday/Saturday nightlife, standard van fleet.",
        days=14, scooters=400, demand_scale=0.6, hidden_factor=True, hotspots=[(1, 9)], hotspot_day=8,
        events=[dict(type="road_closure", name="Ремонт центрального моста", cells=[(6, 7)], start=4, end=8),
                dict(type="construction", name="Стройка у ТЦ (кварталы огорожены)", cells=[(8, 2), (8, 3), (9, 2), (9, 3)], start=7, end=11),
                dict(type="concert", name="Концерт на набережной", cells=[(4, 9)], start=12, end=12, amp=5.0, attract=4.0)],
        ops=[("deploy", 6, 5, 240), ("morning", 6, 3, 180), ("day", 10, 2, 150), ("day", 17, 2, 150),
             ("night", 21, 1, 120)]),
    "hard": dict(
        description="Four weeks up to the New Year holidays (29-31 Dec pre-holiday, 1-3 Jan holidays), "
                    "three new hotspots from day 15, hidden zone factors, fewer scooters and a tighter "
                    "van fleet.",
        days=28, scooters=350, demand_scale=0.65, hidden_factor=True, hotspots=[(1, 9), (9, 1), (0, 5)],
        hotspot_day=15,
        events=[dict(type="road_closure", name="Ремонт северного моста", cells=[(2, 8)], start=3, end=8),
                dict(type="construction", name="Реконструкция квартала у центра", cells=[(7, 3), (7, 4), (8, 3), (8, 4)], start=10, end=16),
                dict(type="road_closure", name="Перекрытие южного моста", cells=[(10, 7)], start=18, end=20),
                dict(type="concert", name="Концерт на набережной", cells=[(6, 8)], start=19, end=19, amp=5.0, attract=4.0)],
        ops=[("deploy", 6, 4, 240), ("morning", 6, 2, 180), ("day", 10, 2, 120), ("day", 17, 2, 120),
             ("night", 21, 1, 90)]),
}

RULES = dict(no_parking_in_closed_zones=True,
             min_battery=15, collect_below=40, walk_radius_km=0.75, ride_km_factor=1.25,
             ride_km_offset=0.2, battery_base=1.0, battery_per_km=4.0, ride_min_base=3.0,
             ride_min_per_km=4.0, rented_scooter_available="next hour",
             walk_probability=0.5, overnight_charging="at 23:00 every scooter below collect_below "
             "goes to the depot (automatic); at the 'deploy' operation the policy routes them out")
# Quiet zones: no / limited scooter parking while people crowd there (geofences)
SENSITIVE = [
    dict(type="school", name="Школа №1", cell=(2, 2), start_hour=7, end_hour=16, cap=0),
    dict(type="school", name="Школа №2", cell=(9, 9), start_hour=7, end_hour=16, cap=0),
    dict(type="school", name="Гимназия", cell=(10, 5), start_hour=7, end_hour=16, cap=0),
    dict(type="hospital", name="Городская больница", cell=(5, 11), start_hour=0, end_hour=24, cap=2),
    dict(type="tourist", name="Главная площадь", cell=(5, 4), start_hour=10, end_hour=20, cap=3),
    dict(type="culture", name="Драмтеатр", cell=(3, 4), start_hour=17, end_hour=23, cap=2),
]
VANS = dict(crew=1, capacity=30, speed_kmh=20.0, stop_min=4.0, per_scooter_min=1.5, reload_min=10.0)


def make_city(level):
    """The city of a level with all its (hidden) truth effects + the public event list."""
    p = LEVELS[level]
    city = City(demand_scale=p["demand_scale"], hidden_factor=p["hidden_factor"])
    city.events = [dict(zone=city.cell_index[rc], start=p["hotspot_day"], amp=1.6, attract=1.5)
                   for rc in p["hotspots"]]
    public = []
    for e in p["events"]:
        ev = dict(type=e["type"], name=e["name"], start_day=e["start"], end_day=e["end"], temporary=True)
        if e["type"] == "road_closure":
            ev["cells"] = [list(rc) for rc in e["cells"]]
            ev["road_km"] = np.round(city.road_km_blocked(e["cells"]), 2).tolist()
            city.events.append(dict(type="road_closure", cells=e["cells"], start=e["start"], end=e["end"]))
        else:
            zones = [city.cell_index[rc] for rc in e["cells"]]
            ev["zones"] = zones
            if e["type"] == "construction":
                city.events.append(dict(type="construction", zones=zones, start=e["start"], end=e["end"]))
            else:
                city.events.append(dict(type="concert", zone=zones[0], start=e["start"], end=e["end"],
                                        amp=e["amp"], attract=e["attract"]))
        public.append(ev)
    return city, public


def build(level, seed):
    p = LEVELS[level]
    city, public = make_city(level)
    rng = np.random.default_rng(seed)
    requests = []
    for day in range(p["days"]):
        rows = []
        for h in range(24):
            n = rng.poisson(city.origin_rates(day, h))
            P = city.dest_probs(day, h)
            for z in np.flatnonzero(n):
                for _ in range(n[z]):
                    d = int(rng.choice(city.Z, p=P[z]))
                    rows.append([h, int(rng.integers(0, 60)), int(z), d, int(rng.random() < RULES["walk_probability"])])
        rows.sort(key=lambda r: (r[0], r[1]))
        requests.append([v for r in rows for v in r])       # flat: hour, minute, zone, dest, walk
    init_p = city.feat[:, 0] / city.feat[:, 0].sum()
    return dict(
        name=level, difficulty=level, seed=seed, description=p["description"], days=p["days"],
        start_date=str(date_of(0)),
        calendar=[dict(day=d, date=str(date_of(d)), dow=int(effective_dow(d, 12)), kind=day_kind(d))
                  for d in range(p["days"])],
        city=dict(rows=city.size, cols=city.size, cell_km=city.cell_km,
                  water=[[r, c] for r in range(city.size) for c in range(city.size) if city.water[r, c]],
                  bridges=[[r, city.river_col[r]] for r in range(city.size) if not city.water[r, city.river_col[r]]],
                  poi_names=TYPES,
                  zones=[dict(id=i, r=int(r), c=int(c), poi=[round(float(x), 3) for x in city.feat[i]])
                         for i, (r, c) in enumerate(city.cells)],
                  depot=int(city.depot), depots=[int(city.depot)],
                  road_km=np.round(city.road_km, 2).tolist()),
        fleet=dict(n_scooters=p["scooters"],
                   initial_zone=rng.choice(city.Z, p["scooters"], p=init_p).tolist(),
                   initial_battery=np.round(rng.uniform(50, 100, p["scooters"]), 1).tolist()),
        rules=RULES,
        events=public,
        economics=dict(currency="RUB", unlock=50, per_minute=8, van_per_km=35, van_per_shift=1500,
                       crew_extra_per_shift=1000, note="illustrative tariffs for the profit KPI"),
        sensitive=[dict(type=q["type"], name=q["name"], zone=int(city.cell_index[q["cell"]]),
                        start_hour=q["start_hour"], end_hour=q["end_hour"], cap=q["cap"])
                   for q in SENSITIVE] if level != "easy" else [],
        vans=dict(**VANS, operations=[dict(name=n, hour=h, vans=v, shift_min=s) for n, h, v, s in p["ops"]]),
        truth=dict(note="Replayed by the evaluator. Policies must NOT read this block.",
                   requests=requests,
                   requests_format="per day a flat list of [hour, minute, zone, dest, walk] rows",
                   hidden_zone_factor=np.round(city.zone_factor, 3).tolist(),
                   hidden_events=[dict(zone=e["zone"], start_day=e["start"]) for e in city.events
                                  if e.get("type", "hotspot") == "hotspot"]),
    )


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "scenarios"), exist_ok=True)
    for i, level in enumerate(["easy", "medium", "hard"]):
        sc = build(level, seed=100 + i)
        path = os.path.join(HERE, "scenarios", f"{level}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(sc, f, separators=(",", ":"))
        n = sum(len(r) // 5 for r in sc["truth"]["requests"])
        print(f"{level}: {sc['days']} days, {sc['fleet']['n_scooters']} scooters, {n} requests "
              f"({n / sc['days']:.0f}/day), {os.path.getsize(path) / 1e6:.2f} MB")
