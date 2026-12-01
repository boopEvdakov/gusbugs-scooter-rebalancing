"""Turn one logged benchmark day into ../docs/steps.js for the step-by-step animation
(people asking for scooters, walking, riding; vans picking up and dropping off).

    python run_all.py        # writes results/log_medium_day9_*.json
    python export_steps.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scooter_ai"))
from city import City                                   # noqa: E402

SCEN, DAY = "medium", 8
POLICIES = {"none": "NoRebalance", "smart": "SmartAgent"}


def van_paths(city, routes, depot):
    out = []
    for ev in routes:
        if isinstance(ev, dict):                     # several depots: {"depot": d, "events": [...]}
            depot, ev = ev["depot"], ev["events"]
        zs = [depot] + [z for z, _ in ev] + [depot]
        cells, stops = [], []
        for k, (a, b) in enumerate(zip(zs[:-1], zs[1:])):
            p = city.road_path(a, b) if a != b else [city.cells[a]]
            if cells:
                p = p[1:]
            cells += [[int(r), int(c)] for r, c in p]
            if k < len(ev):
                stops.append([int(ev[k][0]), int(ev[k][1]), len(cells) - 1])   # zone, delta, path index
        out.append(dict(path=cells, stops=stops))
    return out


def main():
    sc = json.load(open(os.path.join(HERE, "scenarios", f"{SCEN}.json"), encoding="utf-8"))
    city = City()
    data = dict(day=DAY, date=sc["calendar"][DAY]["date"], dow=sc["calendar"][DAY]["dow"],
                city=dict(cells=[[z["r"], z["c"]] for z in sc["city"]["zones"]], water=sc["city"]["water"],
                          bridges=sc["city"]["bridges"], depot=sc["city"]["depot"],
                          type=[int(max(range(6), key=lambda k: z["poi"][k])) for z in sc["city"]["zones"]]),
                fleet=sc["fleet"]["n_scooters"], policies={},
                events=[{k: v for k, v in e.items() if k != "road_km"} for e in sc["events"]
                        if e["start_day"] <= DAY <= e["end_day"]])
    data["closed_cells"] = [c for e in data["events"] if e["type"] == "road_closure" for c in e["cells"]]
    data["closed_zones"] = [z for e in data["events"] if e["type"] == "construction" for z in e["zones"]]
    data["sensitive"] = sc.get("sensitive", [])
    for key, name in POLICIES.items():
        log = json.load(open(os.path.join(HERE, "results", f"log_{SCEN}_day{DAY}_{name}.json")))
        hours = []
        for h, H in enumerate(log["hours"]):
            ops = [dict(op=o["op"], km=o["km"], vans=van_paths(city, o["routes"], sc["city"]["depot"]))
                   for o in H["ops"] if o["routes"]]
            hours.append(dict(pre=H["pre"], post=H["post"], ops=ops, req=H["req"], bonus=H.get("bonus", [])))
        data["policies"][key] = dict(hours=hours)
    out = os.path.join(HERE, "..", "docs", "steps.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("window.STEPS_DATA = ")
        json.dump(data, f, separators=(",", ":"))
        f.write(";\n")
    print(f"wrote docs/steps.js: {os.path.getsize(out) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
