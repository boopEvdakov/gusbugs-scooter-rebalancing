"""Expected results of the brief for every benchmark (easy / medium / hard):

  1. allocation plan  - which van is assigned to which zones and how many scooters it picks / drops;
  2. route sheet      - for each van the sequence of zones, the road path between them (A* on the
                        travel-time graph of that hour) with departure / arrival times and km;
  3. final metric     - the total time to complete all tasks = the maximum time among the vans.

The operation shown per benchmark is the one hit by an unannounced road incident where re-planning
changed the most (paired comparison with the same routes driven without re-planning), so the sheet also
shows the re-planned remainder of every van. Aggregates over ALL operations of the run are in the summary.

    python route_sheets.py      -> results/route_sheets.md, results/route_sheets.json
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench                                                    # noqa: E402
import scooter_ai_policy as P                                   # noqa: E402

SCENARIOS = ["easy", "medium", "hard"]


def hhmm(m):
    m = int(round(m))
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def job(scen):
    sc = json.load(open(os.path.join(HERE, "scenarios", f"{scen}.json"), encoding="utf-8"))
    agent = P.SmartAgent()
    s, per_day, _ = bench.evaluate(sc, agent, verbose=False)
    incs = [i for d in per_day for i in d["incidents"]]

    def gain(i):
        w = i.get("without_replan") or {}
        return (w.get("violations", 0) - i["violations"], w.get("makespan_min", 0) - i["makespan_min"])
    pick = max(incs, key=gain) if incs else None
    day = pick["day"] if pick else sc["days"] // 2
    agent2 = P.SmartAgent()                                      # same run again, now with the log of that day
    _, _, log = bench.evaluate(sc, agent2, log_days=[day], verbose=False)
    ops = log[day]["ops"]
    op = next((o for o in ops if pick and o["hour"] == pick["hour"]), None) or \
        max(ops, key=lambda o: o.get("makespan_min", 0))
    roads = bench.Roads(sc)
    world = bench.World(sc)
    world.set_day(day)
    cells = [(z["r"], z["c"]) for z in sc["city"]["zones"]]
    inc = op.get("incident")
    vans = []
    for sh in op["sheets"]:
        legs = []
        for lg in sh["legs"]:
            extra = inc["cells"] if inc and lg["depart_min"] >= inc["minute"] else []
            hour = (sh["start_min"] + int(lg["depart_min"])) // 60
            path = roads.path(lg["from_zone"], lg["zone"], hour, tuple(world.blocked) + tuple(map(tuple, extra)))
            legs.append(dict(lg, frm=list(cells[lg["from_zone"]]), to=list(cells[lg["zone"]]), path=path,
                             depart=hhmm(sh["start_min"] + lg["depart_min"]), arrive=hhmm(sh["start_min"] + lg["arrive_min"])))
        vans.append(dict(van=sh["van"] + 1, depot=list(cells[sh["depot"]]), finish=hhmm(sh["start_min"] + sh["finish_min"]),
                         minutes=sh["finish_min"], km=sh["km"], replanned=sh["replanned"], legs=legs))
    replans = [r for r in agent2.replans if r["day"] == day and r["hour"] == op["hour"]]
    opdef = next(o for o in sc["vans"]["operations"] if o["hour"] == op["hour"])
    return dict(scenario=scen, summary={k: s[k] for k in ("served_rate", "van_km_per_day", "violations", "score",
                                                         "makespan_mean_min", "makespan_max_min", "incidents",
                                                         "incidents_replanned", "incident_overtime_min")},
                incidents=incs, day=day, date=sc["calendar"][day]["date"], op=op["op"], hour=op["hour"],
                for_hour=opdef.get("for_hour"), shift_min=opdef["shift_min"], n_vans=opdef["vans"],
                capacity=sc["vans"]["capacity"], makespan_min=op["makespan_min"], km=op["km"], incident=inc,
                vans=vans, replans=[dict(van=r["van"] + 1, minute=r["minute"],
                                         before=[[list(cells[x["zone"]]), x.get("drop", -len(x.get("pick", [])) if "pick" in x else 0)] for x in r["before"]],
                                         after=[[list(cells[x["zone"]]), x.get("drop", -len(x.get("pick", [])) if "pick" in x else 0)] for x in r["after"]])
                                    for r in replans],
                closed_today=[list(c) for c in world.blocked])


def act(lg):
    return {"pick": f"забрать {lg['qty']}", "drop": f"оставить {lg['qty']}", "reload": f"загрузить {lg['qty']} заряженных",
            "return": "возврат на базу", "pass": "проезд"}[lg["action"]]


def main():
    with ProcessPoolExecutor(3) as ex:
        out = list(ex.map(job, SCENARIOS))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "route_sheets.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["# Allocation plans, route sheets and total time (brief: expected results)\n",
         "Our agent (`SmartAgent`). Cells are (row, column) of the 12x12 city, 0.5 km per block. Travel times "
         "come from the road graph with traffic of the hour the van drives in (peaks 07-10 and 17-20) and the "
         "roads closed at that moment.\n",
         "## Final metric over the whole run (every operation)\n",
         "| Benchmark | Served % | Score | Total time per operation, mean (min) | worst (min) | Road incidents | re-planned | Overtime after incidents (min) | Violations |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in out:
        s = r["summary"]
        L.append(f"| {r['scenario']} | {100 * s['served_rate']:.1f} | {s['score']:.2f} | {s['makespan_mean_min']:.0f} | "
                 f"{s['makespan_max_min']:.0f} | {s['incidents']} | {s['incidents_replanned']} | {s['incident_overtime_min']:.0f} | {s['violations']} |")
    L += ["\n## Road incidents: re-planning vs keeping the old order (paired: same routes, same state)\n",
          "| Benchmark | Day | Operation | Incident | Total time with / without re-planning (min) | km with / without | Violations with / without |",
          "|---|---|---|---|---|---|---|"]
    for r in out:
        for i in r["incidents"]:
            w = i.get("without_replan") or {}
            L.append(f"| {r['scenario']} | {i['day'] + 1} | {i['op']} {i['hour']:02d}:00 | {i['name']} at +{i['minute']} min | "
                     f"{i['makespan_min']:.0f} / {w.get('makespan_min', 0):.0f} | {i['km']:.1f} / {w.get('km', 0):.1f} | "
                     f"{i['violations']} / {w.get('violations', 0)} |")
    for r in out:
        inc = r["incident"]
        L += [f"\n## {r['scenario']}: day {r['day'] + 1} ({r['date']}), operation `{r['op']}` "
              f"{r['hour']:02d}:00, {r['n_vans']} vans x {r['capacity']} scooters, shift {r['shift_min']} min "
              f"(prepares the {r['for_hour']:02d}:00 slot)\n"]
        if r["closed_today"]:
            L.append(f"Closed today (announced): {', '.join(str(tuple(c)) for c in r['closed_today'])}.\n")
        if inc:
            L.append(f"**Unannounced incident at {hhmm(r['hour'] * 60 + inc['minute'])}:** {inc['name']}, "
                     f"cells {', '.join(str(tuple(c)) for c in inc['cells'])} blocked. "
                     f"{inc['vans_notified']} vans were still on their way and got a re-planned route.\n")
        L += ["### Allocation plan\n", "| Van | Depot | Zones in visiting order (+ pick, − drop, R reload) | Scooters handled |",
              "|---|---|---|---|"]
        for v in r["vans"]:
            seq = []
            for lg in v["legs"]:
                if lg["action"] == "pick":
                    seq.append(f"{tuple(lg['to'])}+{lg['qty']}")
                elif lg["action"] == "drop":
                    seq.append(f"{tuple(lg['to'])}−{lg['qty']}")
                elif lg["action"] == "reload":
                    seq.append(f"R{tuple(lg['to'])}")
            n = sum(lg["qty"] for lg in v["legs"] if lg["action"] == "drop")
            L.append(f"| {v['van']} | {tuple(v['depot'])} | {' → '.join(seq) or '—'} | {n} dropped |")
        L.append("\n### Route sheets\n")
        for v in r["vans"]:
            L += [f"**Van {v['van']}** (depot {tuple(v['depot'])}): back at {v['finish']}, {v['minutes']:.0f} min, "
                  f"{v['km']:.1f} km{' — re-planned after the incident' if v['replanned'] else ''}\n",
                  "| # | From → to | Road path (cells) | Leaves | Arrives | Drive, min | km | Action |",
                  "|---|---|---|---|---|---|---|---|"]
            for k, lg in enumerate(v["legs"], 1):
                path = " ".join(f"{a},{b}" for a, b in lg["path"]) if lg["path"] else "—"
                L.append(f"| {k} | {tuple(lg['frm'])} → {tuple(lg['to'])} | {path} | {lg['depart']} | {lg['arrive']} | "
                         f"{lg['leg_min']:.1f} | {lg['leg_km']:.1f} | {act(lg)} |")
            L.append("")
        if r["replans"]:
            L += ["### Re-planning after the incident (remaining stops: zone and +pick / −drop)\n",
                  "| Van | At minute | Before | After |", "|---|---|---|---|"]
            fmt = lambda xs: " → ".join(f"{tuple(z)}{'+' if q < 0 else '−'}{abs(q)}" if q else f"{tuple(z)}" for z, q in xs) or "—"
            for rp in r["replans"]:
                L.append(f"| {rp['van']} | {rp['minute']:.0f} | {fmt(rp['before'])} | {fmt(rp['after'])} |")
        last = max(r["vans"], key=lambda v: v["minutes"]) if r["vans"] else None
        if last:
            L.append(f"\n**Total time to complete all tasks** (maximum among the vans): **{r['makespan_min']:.0f} min** "
                     f"— van {last['van']}, back at {last['finish']}. Total distance {r['km']:.1f} km.\n")
    open(os.path.join(HERE, "results", "route_sheets.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L[:20]))


if __name__ == "__main__":
    main()
