# Feature constructor: 128 runs on `medium` (seed 201)

All on: served 70.8%, profit 35,157 ₽/day, quiet-zone excess 18, violations 0.  All off: served 59.2%, profit 32,315 ₽/day, quiet-zone excess 30, violations 1.

Shapley value of each feature = its average contribution over all 128 combinations.

| Feature | Served, p.p. | Profit, ₽/day | Van km/day | Violations | Quiet-zone excess, scooter-h/day | Score |
|---|---|---|---|---|---|---|
| нейросеть спроса | +1.16 | -1,258 | +21.0 | +1.0 | -2.4 | +0.64 |
| феромоны ACO | +2.14 | -196 | +16.1 | +0.6 | -1.4 | +1.76 |
| разведка UCB | +6.00 | +2,683 | +14.8 | +1.4 | -4.8 | +5.60 |
| маршруты GA | +1.44 | +1,658 | -10.1 | -0.0 | +3.8 | +1.57 |
| учёт событий города | +0.85 | +216 | +3.4 | -3.5 | -0.9 | +1.30 |
| тихие зоны | +0.18 | -114 | +2.7 | -0.5 | -5.4 | +0.31 |
| бонусы клиентам | -0.16 | -148 | -0.9 | +0.1 | -0.8 | -0.14 |
