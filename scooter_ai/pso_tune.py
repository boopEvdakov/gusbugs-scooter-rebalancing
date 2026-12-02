"""Meta-optimization of the agent's hyper-parameters with PSO (Week 11), done honestly:
tune on one demand realization of the 'hard' scenario (TRAIN seed), then compare the default
and the tuned parameters on OTHER demand realizations (TEST seeds) that PSO never saw.

Particle = (k_cov, aco_w, pre_boost, eps_min):
  k_cov     - scooters kept per expected departure in a zone
  aco_w     - weight of the pheromone estimate of departures vs the neural network
  pre_boost - pre-holiday multiplier at malls & entertainment (holiday expert rule)
  eps_min   - share of the fleet that keeps exploring after week 1
Fitness = benchmark score (100 x served share - 0.02 x van km/day - 2 x violations/day).

    python pso_tune.py
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "benchmark"))
import bench                                       # noqa: E402
import make_scenarios                              # noqa: E402
from scooter_ai_policy import SmartAgent           # noqa: E402

NAMES = ["k_cov", "aco_w", "pre_boost", "eps_min"]
LOW = np.array([0.8, 0.0, 1.0, 0.0])
HIGH = np.array([2.2, 0.6, 2.2, 0.12])
DEFAULT = np.array([1.4, 0.3, 1.6, 0.04])
TRAIN_SEED, TEST_SEEDS = 401, [301, 302, 303]
OUT = os.path.join(HERE, "results")
_cache = {}


def scenario(seed):
    if seed not in _cache:
        _cache[seed] = make_scenarios.build("hard", seed)
    return _cache[seed]


def run(x, seed, method):
    agent = SmartAgent()
    agent.method = method
    agent.params = dict(zip(NAMES, map(float, x)))
    s, per_day, _ = bench.evaluate(scenario(seed), agent, verbose=False)
    return s


def fitness(x):
    return run(x, TRAIN_SEED, "greedy")["score"]       # greedy routes: fast enough for 36 runs


def test_job(args):
    x, seed = args
    return run(x, seed, "Sim. Annealing")


def pso(ex, n=6, iters=5, w=0.7, c1=1.5, c2=1.5, seed=0):
    rng = np.random.default_rng(seed)
    x = np.vstack([DEFAULT, rng.uniform(LOW, HIGH, (n - 1, len(NAMES)))])     # default is one particle
    v = rng.uniform(-(HIGH - LOW), HIGH - LOW, x.shape) * 0.2
    f = np.array(list(ex.map(fitness, x)))
    pbest, pf = x.copy(), f.copy()
    g = pbest[pf.argmax()].copy()
    hist = [float(pf.max())]
    print(0, round(hist[-1], 2), dict(zip(NAMES, g.round(3))))
    for it in range(1, iters + 1):
        r1, r2 = rng.random(x.shape), rng.random(x.shape)
        v = w * v + c1 * r1 * (pbest - x) + c2 * r2 * (g - x)      # inertia + cognitive + social
        x = np.clip(x + v, LOW, HIGH)                              # "no-fly zone" outside the bounds
        f = np.array(list(ex.map(fitness, x)))
        better = f > pf
        pbest[better], pf[better] = x[better], f[better]
        g = pbest[pf.argmax()].copy()
        hist.append(float(pf.max()))
        print(it, round(hist[-1], 2), dict(zip(NAMES, g.round(3))))
    return g, hist, float(fitness_default(pf, x))


def fitness_default(pf, x):
    return pf[0]


def main():
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        best, hist, _ = pso(ex)
        jobs = [(DEFAULT, s) for s in TEST_SEEDS] + [(best, s) for s in TEST_SEEDS]
        test = list(ex.map(test_job, jobs))
    k = len(TEST_SEEDS)
    stat = lambda R, key: (float(np.mean([r[key] for r in R])), float(np.std([r[key] for r in R])))
    res = dict(train_seed=TRAIN_SEED, test_seeds=TEST_SEEDS, best=dict(zip(NAMES, map(float, best))),
               default=dict(zip(NAMES, map(float, DEFAULT))), train_score_history=hist,
               test=dict(default=dict(score=stat(test[:k], "score"), served_rate=stat(test[:k], "served_rate"),
                                      van_km=stat(test[:k], "van_km_per_day"), profit=stat(test[:k], "profit_per_day")),
                         tuned=dict(score=stat(test[k:], "score"), served_rate=stat(test[k:], "served_rate"),
                                    van_km=stat(test[k:], "van_km_per_day"), profit=stat(test[k:], "profit_per_day"))))
    with open(os.path.join(OUT, "pso_result.json"), "w") as f:
        json.dump(res, f, indent=1)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import plots  # noqa: F401  (style)
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.plot(range(len(hist)), hist, marker="o", color="#257de0")
    ax.set_xlabel("PSO iteration")
    ax.set_ylabel("best score on the TRAIN seed")
    ax.set_title("PSO tuning of the agent (gBest)")
    fig.savefig(os.path.join(OUT, "10_pso_tuning.png"))
    print(json.dumps(res["test"], indent=1))
    print(res["best"])


if __name__ == "__main__":
    main()
