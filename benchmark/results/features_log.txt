# Feature constructor: 128 runs on `medium` (seed 201)

All on: served 77.6%, profit 253,087 ₽/day, quiet-zone excess 77, violations 0.  All off: served 67.9%, profit 220,540 ₽/day, quiet-zone excess 83, violations 15.

Shapley value of each feature = its average contribution over all 128 combinations.

| Feature | Served, p.p. | Profit, ₽/day | Van km/day | Violations | Quiet-zone excess, scooter-h/day | Score |
|---|---|---|---|---|---|---|
| нейросеть спроса | +2.34 | +9,450 | -0.1 | +3.2 | -11.6 | +2.12 |
| феромоны ACO | +2.21 | +8,625 | +5.8 | +1.2 | +13.6 | +1.66 |
| разведка UCB | -0.26 | -1,218 | +8.1 | +1.2 | +12.4 | -0.84 |
| маршруты GA | +2.24 | +8,878 | +0.1 | +5.2 | -1.1 | +1.53 |
| учёт событий города | +2.12 | +4,099 | +30.0 | -19.7 | +6.8 | +4.20 |
| тихие зоны | +0.81 | +2,189 | +8.8 | -6.0 | -25.2 | +1.99 |
| бонусы клиентам | +0.23 | +523 | -1.9 | -0.0 | -0.8 | +0.29 |
