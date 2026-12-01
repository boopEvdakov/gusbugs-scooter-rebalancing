"""Export a small night-operation instance from the simulated city to PDDL
(pddl/problem.pddl) and check it with a tiny breadth-first STRIPS planner that
implements the same four actions as pddl/domain.pddl.

    python pddl_export.py
Then paste pddl/domain.pddl + pddl/problem.pddl into https://editor.planning.domains/
"""
import os
from collections import deque

import numpy as np

from city import City

HERE = os.path.dirname(os.path.abspath(__file__))


def build_instance(city, n_zones=3, n_low=2, n_deploy=1, cap=2, seed=0):
    rng = np.random.default_rng(seed)
    depot = city.depot
    # three zones near the depot: where low-battery scooters are and where they are wanted
    near = np.argsort(city.road_km[depot])[1:12]
    zones = list(rng.choice(near, n_zones, replace=False))
    locs = {depot: "hub"} | {z: f"z{r}_{c}" for z, (r, c) in ((z, city.cells[z]) for z in zones)}
    names = list(locs.values())
    roads = [(a, b) for a in names for b in names if a != b]          # van can drive between any two
    low = {f"s{i}": locs[zones[i % n_zones]] for i in range(n_low)}  # scooters to collect & charge
    target = {s: locs[zones[(i + 1) % n_zones]] for i, s in enumerate(list(low)[:n_deploy])}
    return dict(locs=names, roads=roads, low=low, target=target, cap=cap)


def to_pddl(inst):
    slots = [f"k{i}" for i in range(inst["cap"])]
    init = ["(van-at van1 hub)", "(hub hub)"]
    init += [f"(road {a} {b})" for a, b in inst["roads"]]
    init += [f"(slot-of {k} van1)" for k in slots] + [f"(free {k})" for k in slots]
    init += [f"(scooter-at {s} {l})" for s, l in inst["low"].items()]
    init += [f"(low {s})" for s in inst["low"]]
    goal = [f"(charged {s})" for s in inst["low"]]
    goal += [f"(scooter-at {s} {l})" for s, l in inst["target"].items()]
    goal += [f"(scooter-at {s} hub)" for s in inst["low"] if s not in inst["target"]]
    nl = "\n    "
    return f"""(define (problem night-shift)
  (:domain scooter-night-ops)
  (:objects
    {' '.join(inst['locs'])} - location
    van1 - van
    {' '.join(inst['low'])} - scooter
    {' '.join(slots)} - slot)
  (:init
    {nl.join(init)})
  (:goal (and
    {nl.join(goal)}))
)
"""


def bfs_plan(inst):
    """Breadth-first search over STRIPS states (Week 5 + Week 12 'planning as search')."""
    slots = [f"k{i}" for i in range(inst["cap"])]
    start = frozenset(["van-at hub"] + [f"at {s} {l}" for s, l in inst["low"].items()]
                      + [f"free {k}" for k in slots] + [f"low {s}" for s in inst["low"]])
    goal = {f"charged {s}" for s in inst["low"]}
    goal |= {f"at {s} {l}" for s, l in inst["target"].items()}
    goal |= {f"at {s} hub" for s in inst["low"] if s not in inst["target"]}

    def succ(st):
        here = next(f.split()[1] for f in st if f.startswith("van-at"))
        for a, b in inst["roads"]:
            if a == here:
                yield f"drive {a} {b}", st - {f"van-at {a}"} | {f"van-at {b}"}
        for s in inst["low"]:
            for k in slots:
                if f"at {s} {here}" in st and f"free {k}" in st:
                    yield f"load {s} {here} {k}", st - {f"at {s} {here}", f"free {k}"} | {f"holds {k} {s}"}
                if f"holds {k} {s}" in st:
                    yield f"unload {s} {here} {k}", st - {f"holds {k} {s}"} | {f"free {k}", f"at {s} {here}"}
            if here == "hub" and f"at {s} hub" in st and f"low {s}" in st:
                yield f"charge {s}", st - {f"low {s}"} | {f"charged {s}"}

    frontier, parent = deque([start]), {start: None}
    while frontier:
        st = frontier.popleft()
        if goal <= st:
            plan = []
            while parent[st]:
                st, a = parent[st]
                plan.append(a)
            return plan[::-1]
        for a, nxt in succ(st):
            if nxt not in parent:
                parent[nxt] = (st, a)
                frontier.append(nxt)
    return None


if __name__ == "__main__":
    city = City(demand_scale=0.6)
    inst = build_instance(city)
    path = os.path.join(HERE, "pddl", "problem.pddl")
    with open(path, "w") as f:
        f.write(to_pddl(inst))
    plan = bfs_plan(inst)
    print(open(path).read())
    print("Optimal plan (BFS, %d steps):" % len(plan))
    for i, a in enumerate(plan, 1):
        print(f"  {i:2d}. {a}")
    with open(os.path.join(HERE, "pddl", "plan_bfs.txt"), "w") as f:
        f.write("\n".join(plan))
