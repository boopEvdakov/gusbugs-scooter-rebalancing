# Scooter Rebalancing Benchmark (easy / medium / hard)

A shared benchmark for the Introduction to AI (Fall 2026) hackathon
"Smart rebalancing and routing of shared scooters". Every team can plug its own
rebalancing and van-routing logic into the same evaluator and get comparable numbers.

- `scenarios/easy.json`, `scenarios/medium.json`, `scenarios/hard.json`: the three inputs
- `bench.py`: the evaluator (Python 3, numpy only)
- two built-in baselines, `NoRebalance` and `StaticMapLayout`

```bash
pip install numpy
python bench.py scenarios/easy.json                                   # both baselines
python bench.py scenarios/hard.json --policy my_team:MyPolicy        # your policy
python bench.py scenarios/medium.json --policy my_team:MyPolicy --log run.json
```

Each run prints one JSON line per policy. `score` is the headline number:

```
score = 100 × served_share − 0.02 × van_km_per_day − 2 × violations_per_day − 0.02 × quiet_excess_per_day
profit = 50 ₽ per ride + 8 ₽ per minute − discounts − (35 ₽/km + 1500 ₽ per van shift [+1000 ₽ per extra crew member])
```

## The three scenarios

All three share the same 12 × 12 city (500 m cells, 132 zones). A river with 3 bridges runs
through it, and there is one depot / charging hub. The calendar starts on Monday 7 Dec 2026.

| | easy | medium | hard |
|---|---|---|---|
| days | 7 | 14 | 28 (up to 3 Jan: 29–31 Dec pre-holiday, 1–3 Jan holidays) |
| scooters | 450 | 400 | 350 |
| ride requests / day | ~1 430 | ~2 290 | ~2 440 |
| demand fully explained by the map | yes | no: hidden per-zone factors | no |
| new hotspot(s) not on the map | – | 1, from day 8 | 3, from day 15 |
| Friday / Saturday nightlife | – | yes | yes |
| vans (deploy / morning / day / night) | 6 / 3 / 3 / – | 5 / 3 / 2 / 1 | 4 / 2 / 2 / 1 |

Demand follows the brief: in the morning homes empty towards transport hubs and offices; in the
daytime people go to the centre, malls and parks; in the evening the flow reverses and leisure
is added; at night demand is near zero, except at nightlife on Fri/Sat.

## Scenario format (JSON)

| key | content |
|---|---|
| `days`, `start_date`, `calendar[]` | `{day, date, dow (0 = Mon), kind: normal \| pre \| holiday}` |
| `city.zones[]` | `{id, r, c, poi[6]}`: POI mix in the order of `city.poi_names` (residential, transport, business, mall, park, nightlife) |
| `city.road_km` | Z × Z road distances in km. Shortest paths on the road grid, so a van crosses the river only on a bridge. **Use these distances.** |
| `city.water`, `city.bridges`, `city.depot` | map details; `depot` is a zone id |
| `fleet` | `n_scooters`, `initial_zone[]`, `initial_battery[]` |
| `rules` | rider and battery rules (below) |
| `vans` | `capacity`, `speed_kmh`, `stop_min`, `per_scooter_min`, `reload_min`, `operations[]` = `{name, hour, vans, shift_min}` |
| `truth` | ride requests replayed by the evaluator, hidden zone factors, events. **Policies must not read it.** |

### Rules the evaluator applies

- **Requests:** every request is `[hour, minute, zone, dest, walk]`. The client takes the free
  scooter with the most battery in `zone`. If there is none and `walk = 1`, the client walks to the
  neighbouring zone (≤ 0.75 km) that has the most free scooters. Otherwise the request is **lost**.
  A policy never sees lost requests: demand is censored.
- **Rides:** a ride takes `3 + 4·km` minutes and uses `1 + 4·km` % battery, where
  `km = 1.25 · straight-line distance + 0.2`. A rented scooter becomes free again next hour, at the
  destination. Scooters below 15 % cannot be rented.
- **Charging:** at 23:00 every scooter below 40 % goes to the depot automatically. At the `deploy`
  operation (06:00) they are fully charged, and the policy routes them out.

### City events, quiet zones, depots, crew (medium / hard)

- **`events`** (announced by the city, visible to policies): `road_closure` changes the van road
  network for some days (`obs["road_km"]` is today's matrix, the closure detour is already in it);
  `construction` closes zones (`obs["closed_zones"]`): no rides start there, riders cannot park there,
  vans may pick scooters up there but must not drop any; `concert` brings an evening crowd.
  All of them are temporary, and the world returns to normal afterwards.
- **`sensitive`** (quiet zones: schools, a hospital, a tourist square, a theatre): between `start_hour`
  and `end_hour` at most `cap` scooters may stand there (0 at schools during the school day). A van
  drop above the limit is a violation. Riders who would end a ride in a full quiet zone park in the
  nearest allowed zone. `quiet_excess` counts the scooter-hours above the limits (exposure).
- **`city.depots`**: one or more depots. Charged scooters wait at the depot nearest to where they
  were collected. A route may be `{"depot": d, "stops": [...]}` and must then reload and return there.
- **`op["crew"]`** (1 or 2 people): two people load 40% faster and park 25% faster, but a shift costs
  `crew_extra_per_shift` more.
- **Incentives (optional):** `policy.incentives(obs) -> {zone: discount_rub}`. A rider whose destination
  is within 0.75 km of a bonus zone parks there instead with probability `min(0.6, discount / 50)`,
  and the discount is subtracted from revenue.

### Hard constraints on van routes (checked for every van)

A van starts at the depot and must be back within `shift_min`:

```
time = Σ drive (road_km / speed) + stop_min per stop with pick/drop
       + per_scooter_min per scooter handled + reload_min per depot reload + drive back
```

The load must stay within `[0, capacity]` at all times. At most `vans` vans may be used per
operation. A pick must name scooters that are really in that zone and not charging.

**A van that breaks any rule is rejected as a whole** (nothing it does happens), and the evaluator
counts a violation. During `deploy`, charged scooters that no van delivers stay at the depot,
where they are still available.

## Policy API

```python
class MyPolicy:
    def reset(self, scenario): ...                      # scenario dict (do not use scenario["truth"])

    def deploy(self, obs, charged_ids, op):             # op = {"name": "deploy", "hour", "vans", "shift_min"}
        return [                                        # one list of stops per van
            [{"zone": 17, "drop": 12}, {"zone": 40, "drop": 18},
             {"zone": DEPOT, "reload": True}, {"zone": 41, "drop": 9}],
        ]                                               # a van leaves the depot full (from the charged pool)

    def plan(self, obs, op):                            # other operations (morning / day / night)
        return [[{"zone": 5, "pick": [12, 87, 140]}, {"zone": 9, "drop": 3}]]

    def end_of_day(self, day_log): ...                  # learn from the day
```

`obs` contains `day, hour, date, dow, day_kind`, plus per-scooter arrays `scooter_zone`, `battery`,
`charging`, `available`, `collected_from`. It also contains `counts` (free scooters per zone),
`last_hour_trips`, `road_km` (today's road network), `closed_zones`, `events`, `depots` and
`quiet_now` (`{zone: limit}` for this hour).

`day_log` contains `trips` (hour, minute, origin, dest, scooter, km, minutes) and, per hour,
`supply` (free scooters per zone at the start of the hour) and `left` (free scooters at the end of
the hour). Both baselines in `bench.py` are short examples, and `depot_routes()` is a ready
nearest-neighbour delivery router that respects all constraints.

## Reference results

See `results/results.md` (`python run_all.py`). Extra experiments with our agent:
`run_events.py` (adaptation to city events), `run_features.py` (all 128 on/off combinations of 7
features + Shapley values), `run_fleet.py` (depot placement as a p-median problem; crew × capacity). The scenarios are generated by `make_scenarios.py`
(fixed seeds), from the city model in `../scooter_ai`.
