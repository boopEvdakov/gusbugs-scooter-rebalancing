# Feature constructor: 128 runs on `medium` (seed 201)

All on: served 72.2%, profit 36,266 ₽/day, quiet-zone excess 23, violations 0.  All off: served 59.2%, profit 32,315 ₽/day, quiet-zone excess 30, violations 1.

Shapley value of each feature = its average contribution over all 128 combinations.

| Feature | Served, p.p. | Profit, ₽/day | Van km/day | Violations | Quiet-zone excess, scooter-h/day | Score |
|---|---|---|---|---|---|---|
| нейросеть спроса | +1.48 | -970 | +21.6 | +1.2 | -0.9 | +0.90 |
| феромоны ACO | +2.13 | -220 | +17.1 | +0.6 | -0.1 | +1.70 |
| разведка UCB | +6.36 | +2,756 | +17.5 | +1.6 | -3.3 | +5.84 |
| маршруты (отжиг) | +1.69 | +1,816 | -7.2 | +0.6 | +3.2 | +1.68 |
| учёт событий города | +1.21 | +347 | +5.2 | -4.6 | +0.8 | +1.74 |
| тихие зоны | +0.06 | +257 | -5.1 | -0.9 | -5.7 | +0.39 |
| бонусы клиентам | +0.11 | -34 | +0.6 | +0.3 | -1.8 | +0.09 |
