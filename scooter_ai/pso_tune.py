"""Meta-optimization of the planner's hyper-parameters with PSO (Week 11).

Particle = (k_cov, sigma_km, cooling):
  k_cov    - how many scooters per expected departure we keep in a zone
  sigma_km - width of the "small step" Gaussian when choosing drop zones
  cooling  - how fast exploration cools down after the first week
Fitness = served share of requests on days 7-13 (simulation, greedy router for speed).

    python pso_tune.py
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from main import OUT, run_policy

LOW = np.array([0.8, 0.5, 0.5])
HIGH = np.array([2.2, 4.0, 0.95])
NAMES = ["k_cov", "sigma", "cooling"]


def fitness(x):
    over = dict(zip(NAMES, map(float, x)))
    r = run_policy("smart (NN+ACO+UCB)", days=14, method="greedy", overrides=over)
    m = r["metrics"][7:]
    return sum(d["served"] for d in m) / sum(d["requests"] for d in m)


def pso(n=6, iters=5, w=0.7, c1=1.5, c2=1.5, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.uniform(LOW, HIGH, (n, 3))
    v = rng.uniform(-(HIGH - LOW), HIGH - LOW, (n, 3)) * 0.2
    with ProcessPoolExecutor(max_workers=min(n, os.cpu_count() or 2)) as ex:
        f = np.array(list(ex.map(fitness, x)))
        pbest, pf = x.copy(), f.copy()
        g = pbest[pf.argmax()].copy()
        hist = [float(pf.max())]
        print(0, hist[-1], dict(zip(NAMES, g.round(3))))
        for it in range(1, iters + 1):
            r1, r2 = rng.random((n, 3)), rng.random((n, 3))
            v = w * v + c1 * r1 * (pbest - x) + c2 * r2 * (g - x)   # inertia + cognitive + social
            x = np.clip(x + v, LOW, HIGH)                          # no-fly zone outside bounds
            f = np.array(list(ex.map(fitness, x)))
            better = f > pf
            pbest[better], pf[better] = x[better], f[better]
            g = pbest[pf.argmax()].copy()
            hist.append(float(pf.max()))
            print(it, hist[-1], dict(zip(NAMES, g.round(3))))
    return g, hist


if __name__ == "__main__":
    best, hist = pso()
    res = dict(best=dict(zip(NAMES, map(float, best))), served_rate_history=hist)
    with open(os.path.join(OUT, "pso_result.json"), "w") as f:
        json.dump(res, f, indent=1)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import plots  # noqa: F401  (style)
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.plot(range(len(hist)), [100 * h for h in hist], marker="o", color="#257de0")
    ax.set_xlabel("PSO iteration")
    ax.set_ylabel("best served share, %")
    ax.set_title("PSO tuning of planner hyper-parameters (gBest)")
    fig.savefig(os.path.join(OUT, "10_pso_tuning.png"))
    print(res)
