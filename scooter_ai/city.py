"""City model: a grid of zones with POI features, a hidden "true" demand model
(what the operator does NOT know), and road distances for vans computed with A*.

Course links:
  * A* / Uniform-Cost Search (Week 5-6) -> road distances between zones.
"""
import datetime as dt
import heapq
import math

import numpy as np

TYPES = ["residential", "transport", "business", "mall", "park", "nightlife"]
SLOT_NAMES = ["morning 7-10", "day 10-17", "evening 17-22", "night 22-7"]
SLOT_HOURS = [[7, 8, 9], list(range(10, 17)), list(range(17, 22)),
              [22, 23, 0, 1, 2, 3, 4, 5, 6]]
DOW_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def slot_of(hour):
    if 7 <= hour < 10:
        return 0
    if 10 <= hour < 17:
        return 1
    if 17 <= hour < 22:
        return 2
    return 3


def bump(h, mu, sigma):
    d = abs(h - mu) % 24
    d = min(d, 24 - d)
    return math.exp(-0.5 * (d / sigma) ** 2)


def effective_dow(day, hour):
    """Hours before 5 AM belong to the previous evening (Friday night = Fri)."""
    return (day if hour >= 5 else day - 1) % 7          # day 0 = Monday


# ---------------------------------------------------------------- calendar
START_DATE = dt.date(2026, 12, 7)                       # day 0 = Monday, 7 Dec 2026
PRE_HOLIDAYS = {dt.date(2026, 12, 29), dt.date(2026, 12, 30), dt.date(2026, 12, 31)}
HOLIDAYS = {dt.date(2027, 1, d) for d in range(1, 9)}   # Russian New Year holidays


def date_of(day):
    return START_DATE + dt.timedelta(days=int(day))


def day_kind(day, hour=12):
    """'pre' (eve of a holiday), 'holiday' or 'normal' for the effective day."""
    d = date_of(day if hour >= 5 else day - 1)
    if d in HOLIDAYS:
        return "holiday"
    if d in PRE_HOLIDAYS:
        return "pre"
    return "normal"


def is_new_year_eve(day, hour):
    return date_of(day if hour >= 5 else day - 1) == dt.date(2026, 12, 31)


# Pre-holiday shopping & parties; holidays: people stay home, offices closed
KIND_MULT = {
    "pre": np.array([1.0, 1.05, 0.8, 1.8, 1.0, 1.6]),
    "holiday": np.array([0.7, 0.5, 0.25, 0.9, 1.0, 0.9]),
}


# ---------------------------------------------------------------- hidden truth
# Departures per hour per unit of POI density: list of (amplitude, peak hour, width)
ORIGIN_PROFILE = {
    "residential": ([(3.0, 8, 1.2), (0.5, 13, 3), (0.8, 19, 2)],
                    [(1.2, 11, 2.5), (0.8, 16, 3), (0.6, 20, 2)]),
    "transport": ([(1.5, 9, 1.2), (3.0, 18, 1.5)],
                  [(0.8, 13, 4), (1.0, 18, 2)]),
    "business": ([(0.4, 11, 2), (1.5, 13, 1.5), (3.0, 18, 1.3)],
                 [(0.3, 14, 4)]),
    "mall": ([(1.2, 15, 3), (1.0, 19, 2)],
             [(2.0, 15, 3.5), (1.0, 19, 2)]),
    "park": ([(0.8, 14, 3), (1.5, 19, 1.5)],
             [(2.0, 14, 3), (1.5, 19, 2)]),
    "nightlife": ([(1.5, 21, 1.5), (0.4, 23.5, 1.5)],
                  [(1.5, 21, 1.5), (0.4, 23.5, 1.5)]),
}
PARTY_BUMPS = [(1.0, 21, 1.5), (3.0, 0.5, 2.0)]        # Fri & Sat nights, nightlife

# Day-of-week multipliers per type: "on some days demand is higher here, on others there"
DOW_MULT = np.array([
    # res  trans  bus  mall  park  night
    [1.00, 1.05, 1.10, 0.80, 0.80, 0.60],   # Mon
    [1.00, 1.00, 1.05, 0.90, 0.90, 0.70],   # Tue
    [1.00, 1.00, 1.00, 1.10, 1.20, 0.90],   # Wed (sports / park events evening)
    [1.00, 1.00, 1.00, 1.00, 1.00, 1.00],   # Thu
    [0.95, 1.10, 0.75, 1.30, 1.10, 1.40],   # Fri (short office day, malls, bars)
    [1.00, 0.80, 1.00, 1.30, 1.30, 1.30],   # Sat
    [1.00, 0.80, 1.00, 0.90, 1.50, 0.70],   # Sun (parks & embankments)
])

# Destination attractiveness of each type per slot (brief: who goes where when)
ATTRACT = np.array([
    # res  trans  bus  mall  park  night
    [0.3, 3.0, 3.0, 0.3, 0.3, 0.1],   # morning: to transport hubs & offices
    [0.5, 1.0, 2.0, 2.5, 2.0, 0.5],   # day: center, malls, parks
    [3.0, 2.0, 0.3, 1.0, 1.5, 2.0],   # evening: flow reverses + leisure
    [3.0, 0.2, 0.2, 0.2, 0.2, 1.0],   # night: home
])


CODE_TYPE = {"R": 0, "T": 1, "B": 2, "M": 3, "P": 4, "N": 5}   # map editor codes; "W" water, "=" bridge


class City:
    """layout (optional, from the map editor / API):
        {"size": N, "cells": ["RRTW=...", ...] (N strings of N codes), "depots": [[r, c], ...]}
    Codes: R residential, T transit, B business, M mall, P park, N nightlife, W water, = bridge."""

    def __init__(self, size=12, seed=7, demand_scale=1.0, events=None, hidden_factor=True, layout=None):
        rng = np.random.default_rng(seed)
        if layout is not None:
            size = int(layout["size"])
        H = W = size
        self.size = size
        self.cell_km = 0.5
        self.layout = layout
        if layout is not None:
            self._init_from_layout(layout, rng, demand_scale, events, hidden_factor)
            return

        # River with three bridges. Bridges are roads, not demand zones.
        river = np.zeros((H, W), bool)
        bridges = {2, 6, 10}
        self.river_col = [8 if r < 6 else 7 for r in range(H)]
        for r in range(H):
            river[r, self.river_col[r]] = True
        water = river.copy()
        for r in bridges:
            water[r, self.river_col[r]] = False
        self.water = water
        self.passable = ~water
        self.bridge_cells = [(r, self.river_col[r]) for r in sorted(bridges)]

        t = np.zeros((H, W), int)                       # residential by default
        t[4:7, 3:6] = 2                                 # business center
        for rc in [(3, 5), (3, 6), (4, 6)]:
            t[rc] = 5                                   # bars / restaurants / cinemas
        for rc in [(1, 2), (6, 1), (9, 4), (5, 10), (1, 10), (10, 10), (7, 5)]:
            t[rc] = 1                                   # metro / transit hubs
        for rc in [(2, 4), (8, 2), (8, 10)]:
            t[rc] = 3                                   # shopping malls
        for r in range(3, 10):                          # embankment parks
            for c in (self.river_col[r] - 1, self.river_col[r] + 1):
                if 0 <= c < W and t[r, c] == 0:
                    t[r, c] = 4
        for rc in [(10, 2), (10, 3), (11, 3)]:
            t[rc] = 4                                   # big park
        self.type_grid = t
        self._finish(t, river, rng, demand_scale, events, hidden_factor, depot_cells=[(11, 0)], center=(5.0, 4.0))

    def _init_from_layout(self, layout, rng, demand_scale, events, hidden_factor):
        H = W = self.size
        rows = layout["cells"]
        code = np.array([[rows[r][c] for c in range(W)] for r in range(H)])
        river = (code == "W") | (code == "=")
        self.water = code == "W"
        self.passable = ~self.water
        self.bridge_cells = [(r, c) for r in range(H) for c in range(W) if code[r, c] == "="]
        self.river_col = None
        t = np.zeros((H, W), int)
        for r in range(H):
            for c in range(W):
                t[r, c] = CODE_TYPE.get(code[r, c], 0)
        self.type_grid = t
        biz = np.argwhere((t == 2) & ~river)
        center = tuple(biz.mean(0)) if len(biz) else ((H - 1) / 2, (W - 1) / 2)
        depots = [tuple(d) for d in layout.get("depots", [])] or [(H - 1, 0)]
        self._finish(t, river, rng, demand_scale, events, hidden_factor, depot_cells=depots, center=center)

    def _finish(self, t, river, rng, demand_scale, events, hidden_factor, depot_cells, center):
        H = W = self.size
        onehot = np.zeros((H, W, len(TYPES)))
        for r in range(H):
            for c in range(W):
                onehot[r, c, t[r, c]] = 1.0
        pad = np.pad(onehot, ((1, 1), (1, 1), (0, 0)))
        neigh = sum(pad[1 + dr:1 + dr + H, 1 + dc:1 + dc + W]
                    for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc) / 8.0
        feat = onehot + 0.3 * neigh + rng.uniform(0, 0.08, onehot.shape)

        self.cells = [(r, c) for r in range(H) for c in range(W) if not river[r, c]]
        self.Z = len(self.cells)
        self.cell_index = {rc: i for i, rc in enumerate(self.cells)}
        self.coords = np.array(self.cells, float)
        self.feat = np.array([feat[r, c] for r, c in self.cells])   # observable POI mix
        self.ztype = np.array([t[r, c] for r, c in self.cells])
        self.center = np.array(center, float)
        self.dist_center = np.linalg.norm(self.coords - self.center, axis=1) * self.cell_km
        self.depots = [self.cell_index[tuple(d)] for d in depot_cells if tuple(d) in self.cell_index]
        if not self.depots:
            self.depots = [0]
        self.depot = self.depots[0]                     # service hub / charging station

        diff = self.coords[:, None, :] - self.coords[None, :, :]
        self.euclid_km = np.sqrt((diff ** 2).sum(-1)) * self.cell_km
        self.gravity = np.exp(-self.euclid_km / 1.5)
        np.fill_diagonal(self.gravity, 0.0)

        # Hidden per-zone factor the map does NOT explain (a dorm, a popular cafe, a hill...)
        self.zone_factor = np.exp(rng.normal(0.0, 0.45, self.Z)) if hidden_factor else np.ones(self.Z)
        self.demand_scale = demand_scale
        self.events = events or []
        self._rate_cache = {}
        self._dest_cache = {}
        self.road_km = self._all_pairs_road_km()

    # ------------------------------------------------------------ true demand
    # Events (hidden truth effects):
    #   hotspot       {zone, start, amp, attract}            - a new place, permanent from `start`
    #   construction  {zones, start, end}                     - fenced blocks: almost no demand, temporary
    #   concert       {zone, start, end, amp, attract}        - evening crowd in one zone, temporary
    #   road_closure  {cells, start, end}                     - vans must detour (no demand effect)
    def _active_events(self, day):
        out = []
        for i, e in enumerate(self.events):
            t = e.get("type", "hotspot")
            if day >= e["start"] and (t == "hotspot" or day <= e["end"]):
                out.append(i)
        return tuple(out)

    def road_km_blocked(self, cells):
        """All-pairs road distances with some road cells (e.g. a bridge) closed."""
        saved = self.passable.copy()
        for rc in cells:
            self.passable[tuple(rc)] = False
        try:
            return self._all_pairs_road_km()
        finally:
            self.passable = saved

    def origin_rates(self, day, hour):
        """Expected ride requests per zone in this hour (hidden from the operator)."""
        dow = effective_dow(day, hour)
        act = self._active_events(day)
        kind = day_kind(day, hour)
        nye = is_new_year_eve(day, hour)
        key = (hour, dow, act, kind, nye)
        if key not in self._rate_cache:
            weekend = dow in (5, 6) or kind == "holiday"
            prof = np.array([sum(a * bump(hour, mu, s) for a, mu, s in
                                 ORIGIN_PROFILE[name][1 if weekend else 0])
                             for name in TYPES])
            if dow in (4, 5) or nye:
                prof[5] += sum(a * bump(hour, mu, s) for a, mu, s in PARTY_BUMPS) * (2.0 if nye else 1.0)
            prof = prof * DOW_MULT[dow]
            if kind in KIND_MULT:
                prof = prof * KIND_MULT[kind]
            lam = self.demand_scale * self.zone_factor * (self.feat @ prof)
            lam = lam.copy()
            for i in act:
                e = self.events[i]
                t = e.get("type", "hotspot")
                if t == "hotspot":
                    lam[e["zone"]] += self.demand_scale * e["amp"] * (bump(hour, 13, 3) + bump(hour, 19, 2))
                elif t == "construction":
                    lam[e["zones"]] *= 0.1
                elif t == "concert":
                    lam[e["zone"]] += self.demand_scale * e["amp"] * bump(hour, 22, 1.2)   # crowd leaves after the show
            self._rate_cache[key] = lam
        return self._rate_cache[key]

    def dest_probs(self, day, hour):
        dow = effective_dow(day, hour)
        s = slot_of(hour)
        act = self._active_events(day)
        kind = day_kind(day, hour)
        party = (dow in (4, 5) or is_new_year_eve(day, hour)) and s in (2, 3)
        key = (s, party, act, kind)
        if key not in self._dest_cache:
            a = ATTRACT[s].copy()
            if party:
                a[5] = 2.5
            if kind == "pre":
                a[3] *= 1.6
                a[5] *= 1.4
            elif kind == "holiday":
                a[0] *= 1.3
                a[2] *= 0.3
            A = self.feat @ a + 1e-3
            for i in act:
                e = self.events[i]
                t = e.get("type", "hotspot")
                if t == "hotspot":
                    A[e["zone"]] += e["attract"]
                elif t == "construction":
                    A[e["zones"]] *= 0.1
                elif t == "concert" and s == 2:
                    A[e["zone"]] += e["attract"]
            P = self.gravity * A[None, :]
            self._dest_cache[key] = P / P.sum(1, keepdims=True)
        return self._dest_cache[key]

    # ------------------------------------------------------------ A* on roads
    def _neighbors(self, rc):
        r, c = rc
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if not dr and not dc:
                    continue
                nr, nc = r + dr, c + dc
                if not (0 <= nr < self.size and 0 <= nc < self.size) or not self.passable[nr, nc]:
                    continue
                if dr and dc and not (self.passable[r, nc] and self.passable[nr, c]):
                    continue                            # no corner cutting through water
                yield (nr, nc), (14 if dr and dc else 10)   # costs as in the lecture

    @staticmethod
    def _octile(a, b):                                  # admissible & consistent
        dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
        return 10 * max(dr, dc) + 4 * min(dr, dc)

    def astar(self, start, goal=None):
        """A* (Week 6): f = g + h. With goal=None, h = 0 and the search runs to
        exhaustion, i.e. Uniform-Cost Search giving distances to every cell."""
        h = (lambda x: self._octile(x, goal)) if goal is not None else (lambda x: 0)
        g = {start: 0}
        parent = {start: None}
        open_heap = [(h(start), 0, start)]
        closed = set()
        while open_heap:
            f, gc, cur = heapq.heappop(open_heap)
            if cur in closed:
                continue
            closed.add(cur)
            if cur == goal:
                break
            for nxt, step in self._neighbors(cur):
                ng = gc + step
                if nxt not in closed and ng < g.get(nxt, 1e18):
                    g[nxt] = ng
                    parent[nxt] = cur
                    heapq.heappush(open_heap, (ng + h(nxt), ng, nxt))
        return g, parent

    def road_path(self, a, b):
        """Cells of the van route between zones a and b (for plotting)."""
        start, goal = self.cells[a], self.cells[b]
        _, parent = self.astar(start, goal)
        path, cur = [], goal
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        return path[::-1]

    def _all_pairs_road_km(self):
        D = np.zeros((self.Z, self.Z))
        for i, rc in enumerate(self.cells):
            g, _ = self.astar(rc)
            for j, rc2 in enumerate(self.cells):
                D[i, j] = g.get(rc2, 10 ** 4) / 10.0 * self.cell_km   # unreachable island -> 500 km
        return D
