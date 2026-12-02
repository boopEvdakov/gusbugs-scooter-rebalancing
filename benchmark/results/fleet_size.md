# How many scooters to buy (`hard`, our agent, 3 demand seeds, days 8-28)

Same city, demand and vans; only the fleet size and the depots change. Extra profit per added scooter
per day: compare it with the price of a scooter (payback in days = price / this number). Tariffs are
illustrative; the price of scooters and of depots is not included.

| Depots | Scooters | Served % | Lost requests / day | Van km / day | Revenue / day, ₽ | Van cost / day, ₽ | Profit / day, ₽ | Extra profit per added scooter, ₽/day |
|---|---|---|---|---|---|---|---|---|
| 1 corner depot | 150 | 66.9 ± 1.2 | 111 | 70 | 31,026 | 6,141 | 24,885 | — |
| 1 corner depot | 175 | 69.4 ± 0.8 | 103 | 82 | 32,127 | 7,270 | 24,857 | -1 |
| 1 corner depot | 200 | 72.4 ± 1.4 | 93 | 97 | 33,551 | 8,569 | 24,982 | +5 |
| 1 corner depot | 225 | 76.2 ± 0.7 | 80 | 117 | 35,304 | 10,459 | 24,844 | -6 |
| 3 optimal depots | 150 | 65.6 ± 2.1 | 115 | 40 | 30,315 | 4,577 | 25,738 | — |
| 3 optimal depots | 175 | 68.2 ± 3.3 | 107 | 41 | 31,451 | 5,020 | 26,430 | +28 |
| 3 optimal depots | 200 | 71.3 ± 4.5 | 96 | 48 | 32,978 | 5,916 | 27,062 | +25 |
| 3 optimal depots | 225 | 76.7 ± 1.9 | 78 | 59 | 35,502 | 7,361 | 28,142 | +43 |
