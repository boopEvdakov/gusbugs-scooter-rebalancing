"""Figures for the report (matplotlib, saved as PNG into results/)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
import numpy as np                                    # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, ListedColormap   # noqa: E402

from city import DOW_NAMES, SLOT_HOURS, SLOT_NAMES, TYPES, slot_of    # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUES = LinearSegmentedColormap.from_list(
    "blues", ["#f4f8fd", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
WATER = "#d9e6f2"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.titlecolor": TEXT, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 150,
    "savefig.bbox": "tight", "lines.linewidth": 2})


def grid_of(city, values):
    g = np.full((city.size, city.size), np.nan)
    for (r, c), v in zip(city.cells, values):
        g[r, c] = v
    return g


def draw_water(ax, city):
    w = np.where(city.water, 1.0, np.nan)
    ax.imshow(w, cmap=ListedColormap([WATER]), vmin=0, vmax=1)
    for r in range(city.size):
        if not city.water[r, city.river_col[r]]:
            ax.text(city.river_col[r], r, "=", ha="center", va="center", color=MUTED, fontsize=9)


def clean(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)


# ---------------------------------------------------------------------------- figures
def fig_city(city, hotspot, out):
    fig, ax = plt.subplots(figsize=(6.2, 6.2))
    colors = ["#cfd8dc", SERIES[0], SERIES[6], SERIES[3], SERIES[5], SERIES[4]]
    letters = "RTBMPN"
    g = grid_of(city, city.ztype)
    ax.imshow(g, cmap=ListedColormap(colors), vmin=-0.5, vmax=5.5)
    draw_water(ax, city)
    for (r, c), t in zip(city.cells, city.ztype):
        ax.text(c, r, letters[t], ha="center", va="center", fontsize=8,
                color=TEXT if t in (0, 3, 4) else "white")
    dr, dc = city.cells[city.depot]
    ax.text(dc, dr, "D", ha="center", va="center", fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.25", fc=TEXT, ec="none"))
    for h in hotspot:
        ax.add_patch(plt.Rectangle((h[1] - 0.5, h[0] - 0.5), 1, 1, fill=False, ec=SERIES[7], lw=2.5))
    handles = [plt.Rectangle((0, 0), 1, 1, fc=colors[i]) for i in range(6)]
    labels = [f"{letters[i]} - {TYPES[i]}" for i in range(6)]
    handles += [plt.Rectangle((0, 0), 1, 1, fc=WATER), plt.Rectangle((0, 0), 1, 1, fc="none", ec=SERIES[7], lw=2)]
    labels += ["river (= bridge)", "new hotspots (day 15, unknown to the map)"]
    ax.legend(handles, labels, loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=9)
    ax.set_title("Synthetic city: 132 zones of 500 m, D = depot / charging hub")
    clean(ax)
    fig.savefig(os.path.join(out, "01_city_map.png"))
    plt.close(fig)


def fig_nn_slots(city, pred, true, pred_sat, true_sat, out):
    fig, axes = plt.subplots(2, 5, figsize=(15, 6.4))
    cols = [(SLOT_HOURS[s], SLOT_NAMES[s], pred, true) for s in range(4)] + \
           [(SLOT_HOURS[3], "Saturday night", pred_sat, true_sat)]
    for j, (hours, title, P, T) in enumerate(cols):
        t = T[:, hours].sum(1)
        p = P[:, hours].sum(1)
        vmax = max(t.max(), p.max())
        for i, (vals, lab) in enumerate([(t, "hidden truth"), (p, "neural network")]):
            ax = axes[i, j]
            im = ax.imshow(grid_of(city, vals), cmap=BLUES, vmin=0, vmax=vmax)
            draw_water(ax, city)
            clean(ax)
            ax.set_title(f"{title}\n{lab}" if i == 0 else lab, fontsize=10)
        fig.colorbar(im, ax=axes[:, j], shrink=0.6, label="ride requests per slot")
    fig.suptitle("Where demand starts, by part of the day: truth vs NN prediction (unseen Monday / Saturday)",
                 fontweight="bold", color=TEXT)
    fig.savefig(os.path.join(out, "02_nn_demand_maps.png"))
    plt.close(fig)


def fig_zone_roles(city, pred, true, out):
    """'Understanding which zone is what': the network never sees zone labels, yet its
    average 24-hour profile per (hidden) zone type reproduces each type's rhythm."""
    fig, axes = plt.subplots(2, 3, figsize=(14, 6.4), sharex=True)
    h = np.arange(24)
    for ax, t in zip(axes.ravel(), range(len(TYPES))):
        zones = np.flatnonzero(city.ztype == t)
        ax.fill_between(h, true[zones].mean(0), color="#cce3fd", step="mid", label="hidden truth")
        ax.plot(h, pred[zones].mean(0), color=SERIES[0], label="neural network")
        for x0, x1 in [(7, 10), (17, 22)]:
            ax.axvspan(x0 - 0.5, x1 - 0.5, color="#f2f2f2", zorder=0)
        ax.set_title(f"{TYPES[t]} ({len(zones)} zones)")
        ax.set_xticks([0, 7, 10, 17, 22])
    for ax in axes[1]:
        ax.set_xlabel("hour (grey = morning and evening peaks)")
    for ax in axes[:, 0]:
        ax.set_ylabel("ride starts / zone / hour")
    axes[0, 0].legend(loc="upper right")
    fig.suptitle("The NN was never told zone types - its hourly profile per type (Monday) vs the hidden truth",
                 fontweight="bold", color=TEXT)
    fig.savefig(os.path.join(out, "03_nn_zone_roles.png"))
    plt.close(fig)


def fig_dow(city, res, out):
    """Day-of-week pattern learned by the NN for each zone type vs truth."""
    model = res["smart (NN+ACO+UCB)"]["policy"].model
    base_day = 35                     # an ordinary week after the holidays
    fig, axes = plt.subplots(1, 3, figsize=(14, 3.8), sharey=False)
    for ax, t in zip(axes, [4, 5, 2]):
        zones = np.flatnonzero(city.ztype == t)
        tr, pr = [], []
        for k in range(7):
            d = base_day + k
            tr.append(sum(city.origin_rates(d, h)[zones].sum() for h in range(24)))
            pr.append(model.predict(d, list(range(24)))[zones].sum())
        x = np.arange(7)
        ax.bar(x - 0.2, tr, 0.38, color="#b6d5f8", label="hidden truth")
        ax.bar(x + 0.2, pr, 0.38, color=SERIES[0], label="neural network")
        ax.set_xticks(x, DOW_NAMES)
        ax.set_title(f"{TYPES[t]} zones: requests per day")
        ax.grid(axis="x", visible=False)
    axes[0].legend(loc="upper left")
    fig.savefig(os.path.join(out, "04_nn_day_of_week.png"))
    plt.close(fig)


def fig_exploration(summary, hotspot_day, out):
    e = summary["exploration"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    d, eps = zip(*e["eps"])
    ax = axes[0]
    ax.step(np.array(d) + 1, 100 * np.array(eps), where="post", color=SERIES[0])
    for r in e["reheats"]:
        ax.axvline(r + 1, color=SERIES[7], lw=1.2, ls="--")
        ax.text(r + 1.2, 100 * max(eps) * 0.9, "reheat", color=TEXT, fontsize=9)
    ax.axvline(hotspot_day, color=MUTED, lw=1, ls=":")
    ax.text(hotspot_day + 0.2, 2, "new hotspot", color=MUTED, fontsize=9)
    ax.set_xlabel("day")
    ax.set_ylabel("% of fleet exploring")
    ax.set_title("Exploration schedule (SA-like cooling + reheat)")
    ax = axes[1]
    if e.get("surprise"):
        d2, sp = zip(*e["surprise"])
        ax.plot(d2, sp, color=SERIES[0], marker="o", ms=4)
    for r in e["reheats"]:
        ax.axvline(r, color=SERIES[7], lw=1.2, ls="--")
    ax.axvline(hotspot_day, color=MUTED, lw=1, ls=":")
    ax.set_xlabel("day")
    ax.set_ylabel("max over zones of (obs - pred) / sqrt(pred + 1)")
    ax.set_title("Surprise: worst zone vs NN forecast (triggers reheat)")
    fig.savefig(os.path.join(out, "05_exploration_schedule.png"))
    plt.close(fig)


def fig_pheromone(city, res, out):
    pol = res["smart (NN+ACO+UCB)"]["policy"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
    for ax, s, title in zip(axes, [0, 2, 3], ["morning", "evening", "night (weekend)"]):
        wk = 1 if s == 3 else 0
        tau = pol.flow.tau[s, wk]
        out_deg = tau.sum(1)
        ax.imshow(grid_of(city, out_deg), cmap=BLUES, alpha=0.9)
        draw_water(ax, city)
        o, d, w = pol.flow.corridors(s, wk, k=30)
        w = w / w.max()
        for a, b, x in zip(o, d, w):
            (r1, c1), (r2, c2) = city.cells[a], city.cells[b]
            ax.annotate("", xy=(c2, r2), xytext=(c1, r1),
                        arrowprops=dict(arrowstyle="-|>", color=SERIES[1], lw=0.6 + 2.4 * x, alpha=0.85))
        ax.set_title(f"ACO pheromone: {title} corridors")
        clean(ax)
    fig.suptitle("Pheromone = sum of rides (each ride is an ant), evaporates nightly. "
                 "Shade = departures, arrows = 30 strongest O->D edges", color=TEXT)
    fig.savefig(os.path.join(out, "06_aco_pheromone_corridors.png"))
    plt.close(fig)


def fig_policies(res, names, hotspot_day, city, hotspot, out):
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.2))
    hz = [city.cell_index[h] for h in hotspot]
    for k, name in enumerate(names):
        m = res[name]["metrics"]
        d = [x["day"] for x in m]
        axes[0].plot(d, [100 * x["served_rate"] for x in m], color=SERIES[k], label=name)
        axes[1].plot(d, [x["van_km"] for x in m], color=SERIES[k], label=name)
        req = res[name]["req"][:, :, hz].sum((1, 2))
        lost = res[name]["lost"][:, :, hz].sum((1, 2))
        axes[2].plot(d, req - lost, color=SERIES[k], label=name)
    hz_req = res[names[0]]["req"][:, :, hz].sum((1, 2))
    axes[2].plot(range(len(hz_req)), hz_req, color=MUTED, ls=":", lw=1.5, label="requests (truth)")
    for ax, t, y in zip(axes, ["Served share of ride requests", "Van km per day", "Rides served at the 3 new hotspots"],
                        ["%", "km", "rides / day"]):
        ax.axvline(hotspot_day, color=MUTED, lw=1, ls=":")
        ax.axvspan(-0.5, 6.5, color="#f2f2f2", zorder=0)
        ax.set_title(t)
        ax.set_xlabel("day (grey = week 1, heavy exploration)")
        ax.set_ylabel(y)
    axes[2].legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=9)
    axes[0].set_ylim(0, 100)
    fig.savefig(os.path.join(out, "07_policy_comparison.png"))
    plt.close(fig)


def fig_routing(city, summary, curves, res, out):
    rows = summary["routing"]
    ops = list(dict.fromkeys(r["op"] for r in rows))
    methods = list(dict.fromkeys(r["method"] for r in rows))
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.2))
    ax = axes[0]
    x = np.arange(len(ops))
    w = 0.8 / len(methods)
    for k, m in enumerate(methods):
        vals = [next(r["fitness"] for r in rows if r["op"] == op and r["method"] == m) for op in ops]
        ax.bar(x + (k - len(methods) / 2 + 0.5) * w, vals, w * 0.92, color=SERIES[k], label=m)
    ax.set_xticks(x, [f"{op}\n({next(r['n_tasks'] for r in rows if r['op'] == op)} tasks)" for op in ops])
    ax.set_ylabel("fitness = km + 5 x unserved scooters")
    ax.set_title("Route fitness by optimizer (lower is better)")
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=9)
    ax = axes[1]
    op = "morning" if any(k[0] == "morning" for k in curves) else ops[0]
    for k, m in enumerate(methods):
        h = curves.get((op, m))
        if h and m != "greedy":
            ax.plot(np.linspace(0, 1, len(h)), h, color=SERIES[k], label=m)
    ax.set_xlabel("share of the optimizer's budget")
    ax.set_ylabel("best fitness so far")
    ax.set_title(f"Convergence on the '{op}' rebalancing task")
    ax.legend(fontsize=9)
    fig.savefig(os.path.join(out, "08_routing_benchmark.png"))
    plt.close(fig)

    # van routes (simulated annealing) drawn along A* road paths
    routes = res["smart (NN+ACO+UCB)"]["last_routes"]
    op = "morning" if "morning" in routes else next(iter(routes))
    fig, ax = plt.subplots(figsize=(6.4, 6.4))
    ax.imshow(np.where(city.water, np.nan, 0.0), cmap=ListedColormap(["#fafafa"]))
    draw_water(ax, city)
    for k, route in enumerate(routes[op]):
        zs = [z for z, _ in route]
        pts = []
        for a, b in zip(zs[:-1], zs[1:]):
            pts += city.road_path(a, b)
        pr, pc = zip(*pts)
        ax.plot(np.array(pc) + 0.08 * k, np.array(pr) + 0.08 * k, color=SERIES[k], lw=2, label=f"van {k + 1}")
        for z, delta in route:
            if delta:
                r, c = city.cells[z]
                ax.plot(c, r, "o", ms=8, color=SERIES[k], mec="white", mew=1.5)
                ax.text(c + 0.25, r - 0.25, f"{delta:+d}", fontsize=7, color=TEXT)
    dr, dc = city.cells[city.depot]
    ax.text(dc, dr, "D", ha="center", va="center", fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.25", fc=TEXT, ec="none"))
    ax.set_xlim(-0.5, city.size - 0.5)
    ax.set_ylim(city.size - 0.5, -0.5)
    ax.set_title(f"Simulated-annealing routes ({op} rebalancing) along A* road paths\n+k = pick up, -k = drop off")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    clean(ax)
    fig.savefig(os.path.join(out, "09_ga_routes_on_map.png"))
    plt.close(fig)


def make_all(city, res, names, summary, curves, pred, true, pred_sat, true_sat, hotspot, hotspot_day, out):
    fig_city(city, hotspot, out)
    fig_nn_slots(city, pred, true, pred_sat, true_sat, out)
    fig_zone_roles(city, pred, true, out)
    fig_dow(city, res, out)
    fig_exploration(summary, hotspot_day, out)
    fig_pheromone(city, res, out)
    fig_policies(res, names, hotspot_day, city, hotspot, out)
    fig_routing(city, summary, curves, res, out)
