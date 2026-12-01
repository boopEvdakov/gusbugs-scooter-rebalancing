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

# Operations follow the brief's time slots: the fleet (2-5 vans of 10 scooters) works BEFORE the next
# slot starts - 05:00-07:00 before the morning peak, 08:00-10:00 before daytime, 15:00-17:00 before the
# evening, 20:00-22:00 before the night (Fri/Sat). (name, start hour, vans, shift minutes, slot it prepares)
def _ops(vans):
    return [("deploy", 5, vans, 120, 7), ("day", 8, vans, 120, 10), ("day", 15, vans, 120, 17),
            ("night", 20, vans, 120, 21)]


LEVELS = {
    "easy": dict(
        description="One ordinary week. 200 scooters, 5 vans, demand fully explained by the map (no hidden "
                    "zone factors), no announced events, two unannounced road incidents.",
        days=7, scooters=200, demand_scale=0.10, hidden_factor=False, hotspots=[], hotspot_day=None, events=[],
        ops=_ops(5),
        incidents=[dict(day=2, hour=8, minute=20, cells=[(6, 7)], name="ДТП на центральном мосту"),
                   dict(day=5, hour=5, minute=30, cells=[(10, 7)], name="ДТП на южном мосту")]),
    "medium": dict(
        description="Two weeks. 180 scooters, 4 vans. Hidden per-zone demand factors that the map does not "
                    "explain, a new hotspot opens on day 8, Friday/Saturday nightlife, a bridge repair, a "
                    "construction site, a concert and four unannounced road incidents.",
        days=14, scooters=180, demand_scale=0.12, hidden_factor=True, hotspots=[(1, 9)], hotspot_day=8,
        events=[dict(type="road_closure", name="Ремонт центрального моста", cells=[(6, 7)], start=4, end=8),
                dict(type="construction", name="Стройка у ТЦ (кварталы огорожены)", cells=[(8, 2), (8, 3), (9, 2), (9, 3)], start=7, end=11),
                dict(type="concert", name="Концерт на набережной", cells=[(4, 9)], start=12, end=12, amp=5.0, attract=4.0)],
        ops=_ops(4),
        incidents=[dict(day=2, hour=8, minute=25, cells=[(6, 7)], name="ДТП на центральном мосту"),
                   dict(day=9, hour=5, minute=30, cells=[(2, 8)], name="ДТП на северном мосту"),
                   dict(day=11, hour=15, minute=20, cells=[(10, 7)], name="ДТП на южном мосту"),
                   dict(day=13, hour=8, minute=15, cells=[(5, 5)], name="ДТП в деловом центре: квартал перекрыт")]),
    "hard": dict(
        description="Four weeks up to the New Year holidays (29-31 Dec pre-holiday, 1-3 Jan holidays). 150 "
                    "scooters and 3 vans for the busiest demand, three new hotspots from day 15, hidden zone "
                    "factors, two bridge closures, a construction site, a concert and six unannounced road "
                    "incidents.",
        days=28, scooters=150, demand_scale=0.09, hidden_factor=True, hotspots=[(1, 9), (9, 1), (0, 5)],
        hotspot_day=15,
        events=[dict(type="road_closure", name="Ремонт северного моста", cells=[(2, 8)], start=3, end=8),
                dict(type="construction", name="Реконструкция квартала у центра", cells=[(7, 3), (7, 4), (8, 3), (8, 4)], start=10, end=16),
                dict(type="road_closure", name="Перекрытие южного моста", cells=[(10, 7)], start=18, end=20),
                dict(type="concert", name="Концерт на набережной", cells=[(6, 8)], start=19, end=19, amp=5.0, attract=4.0)],
        ops=_ops(3),
        incidents=[dict(day=1, hour=8, minute=20, cells=[(6, 7)], name="ДТП на центральном мосту"),
                   dict(day=5, hour=15, minute=25, cells=[(10, 7)], name="ДТП на южном мосту"),
                   dict(day=9, hour=5, minute=30, cells=[(6, 7)], name="ДТП на центральном мосту"),
                   dict(day=13, hour=8, minute=15, cells=[(5, 5)], name="ДТП в деловом центре: квартал перекрыт"),
                   dict(day=21, hour=8, minute=20, cells=[(2, 8)], name="ДТП на северном мосту"),
                   dict(day=24, hour=15, minute=20, cells=[(6, 7)], name="ДТП на центральном мосту")]),
}

# Traffic (brief: "the map weights vary during the day because of traffic"). Edge travel time =
# km / free_kmh * 60 * (1 + hour_factor[h] * mean congestion of the two blocks).
TRAFFIC = dict(free_kmh=20.0,
               hour_factor=[0.0] * 7 + [1.0, 1.0, 1.0] + [0.35] * 7 + [1.0, 1.0, 1.0] + [0.35, 0.35] + [0.0, 0.0],
               type_congestion=dict(residential=0.3, transport=0.9, business=1.0, mall=0.7, park=0.1, nightlife=0.5),
               bridge_congestion=1.0,
               note="peaks 07-10 and 17-20; at the peak an office block is 2x slower, a park 1.1x")

RULES = dict(no_parking_in_closed_zones=True,
             min_battery=15, collect_below=40, walk_radius_km=0.75, ride_km_factor=1.25,
             ride_km_offset=0.2, battery_base=1.0, battery_per_km=5.0, ride_min_base=2.5,
             ride_min_per_km=3.2, rented_scooter_available="next hour",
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
VANS = dict(crew=1, capacity=10, speed_kmh=20.0, stop_min=4.0, per_scooter_min=1.5, reload_min=10.0)


def add_events(city, events):
    """Attach announced events to the city (truth effects) and return their public description."""
    public = []
    for e in events:
        cells = [tuple(rc) for rc in e["cells"]]
        ev = dict(type=e["type"], name=e["name"], start_day=int(e["start"]), end_day=int(e["end"]), temporary=True)
        if e["type"] == "road_closure":
            ev["cells"] = [list(rc) for rc in cells]
            city.events.append(dict(type="road_closure", cells=cells, start=ev["start_day"], end=ev["end_day"]))
        else:
            zones = [city.cell_index[rc] for rc in cells if rc in city.cell_index]
            if not zones:
                continue
            ev["zones"] = zones
            if e["type"] == "construction":
                city.events.append(dict(type="construction", zones=zones, start=ev["start_day"], end=ev["end_day"]))
            else:
                city.events.append(dict(type="concert", zone=zones[0], start=ev["start_day"], end=ev["end_day"],
                                        amp=e.get("amp", 5.0), attract=e.get("attract", 4.0)))
        public.append(ev)
    return public


def make_city(level):
    """The city of a level with all its (hidden) truth effects + the public event list."""
    p = LEVELS[level]
    city = City(demand_scale=p["demand_scale"], hidden_factor=p["hidden_factor"])
    city.events = [dict(zone=city.cell_index[rc], start=p["hotspot_day"], amp=1.6, attract=1.5)
                   for rc in p["hotspots"]]
    return city, add_events(city, p["events"])


def assemble(city, public, *, name, seed, days, scooters, ops, sensitive, description, vans=None,
             rules=None, feedback=None, layout=None, incidents=None, traffic=None):
    rng = np.random.default_rng(seed)
    requests = []
    for day in range(days):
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
    cityd = dict(rows=city.size, cols=city.size, cell_km=city.cell_km,
                 water=[[r, c] for r in range(city.size) for c in range(city.size) if city.water[r, c]],
                 bridges=[[int(r), int(c)] for r, c in city.bridge_cells],
                 poi_names=TYPES,
                 zones=[dict(id=i, r=int(r), c=int(c), poi=[round(float(x), 3) for x in city.feat[i]])
                        for i, (r, c) in enumerate(city.cells)],
                 depot=int(city.depot), depots=[int(d) for d in city.depots],
                 road_km=np.round(city.road_km, 2).tolist())
    if layout is not None:
        cityd["layout"] = layout
    return dict(
        name=name, difficulty=name, seed=seed, description=description, days=days,
        start_date=str(date_of(0)),
        calendar=[dict(day=d, date=str(date_of(d)), dow=int(effective_dow(d, 12)), kind=day_kind(d))
                  for d in range(days)],
        city=cityd,
        fleet=dict(n_scooters=scooters,
                   initial_zone=rng.choice(city.Z, scooters, p=init_p).tolist(),
                   initial_battery=np.round(rng.uniform(50, 100, scooters), 1).tolist()),
        rules=dict(RULES, **(rules or {})),
        events=public,
        economics=dict(currency="RUB", unlock=50, per_minute=8, van_per_km=35, van_per_shift=800,
                       crew_extra_per_shift=500, note="illustrative tariffs for the profit KPI; a shift is 2 hours"),
        sensitive=sensitive,
        feedback=feedback or [],
        vans=dict(VANS, **(vans or {}), operations=ops),
        traffic=dict(TRAFFIC, **(traffic or {})),
        incidents=[dict(i, cells=[list(c) for c in i["cells"]]) for i in (incidents or [])],
        truth=dict(note="Replayed by the evaluator. Policies must NOT read this block.",
                   requests=requests,
                   requests_format="per day a flat list of [hour, minute, zone, dest, walk] rows",
                   hidden_zone_factor=np.round(city.zone_factor, 3).tolist(),
                   hidden_events=[dict(zone=e["zone"], start_day=e["start"]) for e in city.events
                                  if e.get("type", "hotspot") == "hotspot"]),
    )


def build(level, seed):
    p = LEVELS[level]
    city, public = make_city(level)
    sensitive = [dict(type=q["type"], name=q["name"], zone=int(city.cell_index[q["cell"]]),
                      start_hour=q["start_hour"], end_hour=q["end_hour"], cap=q["cap"])
                 for q in SENSITIVE] if level != "easy" else []
    ops = [dict(name=n, hour=h, vans=v, shift_min=s, for_hour=f) for n, h, v, s, f in p["ops"]]
    return assemble(city, public, name=level, seed=seed, days=p["days"], scooters=p["scooters"], ops=ops,
                    sensitive=sensitive, description=p["description"], incidents=p.get("incidents"))


# ---------------------------------------------------------------- maps from the editor / API
DEFAULT_SETTINGS = dict(days=7, scooters=180, demand_scale=0.12, hidden_factor=True, complaint_rate=0.1,
                        capacity=10, crew=1, traffic=True,
                        ops=dict(deploy=dict(hour=5, vans=4, shift_min=120, for_hour=7),
                                 day10=dict(hour=8, vans=4, shift_min=120, for_hour=10),
                                 day17=dict(hour=15, vans=4, shift_min=120, for_hour=17),
                                 night=dict(hour=20, vans=4, shift_min=120, for_hour=21)))
VALID_CODES = set("RTBMPNW=")


def validate_map(spec):
    """Returns a list of problems (empty = ok)."""
    errs = []
    n = spec.get("size")
    if not isinstance(n, int) or not 6 <= n <= 20:
        return ["size must be an integer 6..20"]
    cells = spec.get("cells")
    if not isinstance(cells, list) or len(cells) != n or any(not isinstance(r, str) or len(r) != n for r in cells):
        return [f"cells must be {n} strings of {n} codes"]
    bad = set("".join(cells)) - VALID_CODES
    if bad:
        errs.append(f"unknown codes {sorted(bad)}; use R T B M P N W =")
    land = sum(ch not in "W=" for row in cells for ch in row)
    if land < 10:
        errs.append("need at least 10 land blocks")
    deps = spec.get("depots") or []
    if not deps:
        errs.append("need at least one depot")
    for d in deps:
        r, c = d
        if not (0 <= r < n and 0 <= c < n) or cells[r][c] in "W=":
            errs.append(f"depot {d} must be on a land block")
    return errs


def build_custom(spec, seed=1, overrides=None):
    """Scenario from a user map: {size, cells, depots, sensitive, events, feedback, settings}."""
    S = dict(DEFAULT_SETTINGS)
    S.update(spec.get("settings", {}))
    S.update(overrides or {})
    layout = dict(size=spec["size"], cells=spec["cells"], depots=spec["depots"])
    city = City(layout=layout, demand_scale=float(S["demand_scale"]), hidden_factor=bool(S["hidden_factor"]))
    city.events = []
    public = add_events(city, [e for e in spec.get("events", []) if e.get("type") in ("road_closure", "construction", "concert")])
    sensitive = [dict(type=q.get("type", "school"), name=q.get("name", q.get("type", "zone")),
                      zone=int(city.cell_index[tuple(q["cell"])]), start_hour=int(q.get("start_hour", 7)),
                      end_hour=int(q.get("end_hour", 16)), cap=int(q.get("cap", 0)))
                 for q in spec.get("sensitive", []) if tuple(q["cell"]) in city.cell_index]
    ops = []
    for key, o in S["ops"].items():
        if int(o.get("vans", 0)) > 0:
            name = "deploy" if key == "deploy" else "morning" if key == "morning" else "night" if key == "night" else "day"
            ops.append(dict(name=name, hour=int(o["hour"]), vans=int(o["vans"]), shift_min=int(o["shift_min"]),
                            crew=int(S["crew"]), for_hour=int(o.get("for_hour", o["hour"]))))
    feedback = [dict(f, zone=int(city.cell_index[tuple(f["cell"])])) for f in spec.get("feedback", [])
                if "cell" in f and tuple(f["cell"]) in city.cell_index]
    incidents = [dict(day=int(i["day"]), hour=int(i["hour"]), minute=int(i.get("minute", 20)),
                      cells=[list(c) for c in i["cells"]], name=i.get("name", "ДТП"))
                 for i in spec.get("incidents", [])]
    traffic = None if S.get("traffic", True) else dict(hour_factor=[0.0] * 24)
    return assemble(city, public, name=spec.get("name", "custom"), seed=seed, days=int(S["days"]),
                    scooters=int(S["scooters"]), ops=ops, sensitive=sensitive, layout=layout,
                    description=spec.get("description", "user map"),
                    vans=dict(capacity=int(S["capacity"]), crew=int(S["crew"])),
                    rules=dict(complaint_rate=float(S["complaint_rate"])), feedback=feedback,
                    incidents=incidents, traffic=traffic)


def level_as_map(level):
    """Built-in level converted to the editor's map format (template for the app)."""
    p = LEVELS[level]
    city, _ = make_city(level)
    letters = "RTBMPN"
    cells = []
    for r in range(city.size):
        row = ""
        for c in range(city.size):
            if (r, c) in city.cell_index:
                row += letters[city.type_grid[r, c]]
            elif city.water[r, c]:
                row += "W"
            else:
                row += "="
        cells.append(row)
    return dict(name=f"{level} (template)", size=city.size, cells=cells, depots=[list(city.cells[city.depot])],
                sensitive=[dict(q, cell=list(q["cell"])) for q in SENSITIVE] if level != "easy" else [],
                events=[dict(e, cells=[list(rc) for rc in e["cells"]]) for e in p["events"]],
                incidents=[dict(i, cells=[list(c) for c in i["cells"]]) for i in p.get("incidents", [])],
                settings=dict(days=min(p["days"], 14), scooters=p["scooters"], demand_scale=p["demand_scale"],
                              hidden_factor=p["hidden_factor"],
                              ops={k: dict(hour=h, vans=v, shift_min=sm, for_hour=f) for k, (_, h, v, sm, f)
                                   in zip(["deploy", "day10", "day17", "night"], p["ops"])}))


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
