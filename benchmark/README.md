# Scooter Rebalancing Benchmark (easy / medium / hard)

A shared benchmark for the Introduction to AI (Fall 2026) hackathon
"Smart rebalancing and routing of shared scooters". Every team can plug its own
rebalancing and van-routing logic into the same evaluator and get comparable numbers.
The parameters follow the brief:

- 150–200 scooters, 2–5 vans of 10 scooters;
- the city is a weighted graph whose travel times change during the day (traffic);
- roads get blocked by events and by **unannounced incidents while the vans are driving**;
- rebalancing happens before each time slot;
- for every benchmark the evaluator reports the allocation plan, a route sheet per van and the
  total time to complete all tasks.

Files:

- `scenarios/easy.json`, `scenarios/medium.json`, `scenarios/hard.json`: the three inputs
- `bench.py`: the evaluator (Python 3, numpy only)
- two built-in baselines, `NoRebalance` and `StaticMapLayout`
- `route_sheets.py`: allocation plans, route sheets and total time for every benchmark → `results/route_sheets.md`

```bash
pip install numpy
python bench.py scenarios/easy.json                                   # both baselines
python bench.py scenarios/hard.json --policy my_team:MyPolicy        # your policy
python bench.py scenarios/medium.json --policy my_team:MyPolicy --log run.json
```

Each run prints one JSON line per policy. `score` is the headline number:

```
score = 100 × served_share − 0.02 × van_km_per_day − 2 × violations_per_day − 0.02 × quiet_excess_per_day
profit = 50 ₽ per ride + 8 ₽ per minute − discounts − (35 ₽/km + 800 ₽ per 2-hour van shift [+500 ₽ per extra crew member])
makespan_mean_min / makespan_max_min = total time to complete all tasks of an operation (the slowest van)
```

## The three scenarios

All three share the same 12 × 12 city (500 m cells, 132 zones). A river with 3 bridges runs
through it, and there is one depot / charging hub. The calendar starts on Monday 7 Dec 2026.

| | easy | medium | hard |
|---|---|---|---|
| days | 7 | 14 | 28 (up to 3 Jan: 29–31 Dec pre-holiday, 1–3 Jan holidays) |
| scooters | 200 | 180 | 150 |
| vans × capacity | 5 × 10 | 4 × 10 | 3 × 10 |
| ride requests / day | ~330 | ~460 | ~340 |
| demand fully explained by the map | yes | no: hidden per-zone factors | no |
| new hotspot(s) not on the map | – | 1, from day 8 | 3, from day 15 |
| Friday / Saturday nightlife | – | yes | yes |
| announced events | – | bridge repair, construction, concert | 2 bridge closures, construction, concert |
| unannounced road incidents (accidents) | 2 | 4 | 6 |

Demand follows the brief: in the morning homes empty towards transport hubs and offices; in the
daytime people go to the centre, malls and parks; in the evening the flow reverses and leisure
is added; at night demand is near zero, except at nightlife on Fri/Sat. An average rental is
10–12 minutes, and a full battery lasts about 20 km (about 65 minutes of riding).

**Van operations (time slots of the brief).** The whole fleet works before each slot starts:

| Operation | Window | Prepares |
|---|---|---|
| `deploy` | 05:00–07:00: charged scooters out | morning, 7–10 |
| `day` | 08:00–10:00 | daytime, 10–17 |
| `day` | 15:00–17:00 | evening, 17–22 |
| `night` | 20:00–22:00 (our agent uses it on Fri/Sat) | night |

`op["for_hour"]` names the slot an operation prepares.

## Scenario format (JSON)

| key | content |
|---|---|
| `days`, `start_date`, `calendar[]` | `{day, date, dow (0 = Mon), kind: normal \| pre \| holiday}` |
| `city.zones[]` | `{id, r, c, poi[6]}`: POI mix in the order of `city.poi_names` (residential, transport, business, mall, park, nightlife) |
| `city.road_km` | Z × Z road distances in km at free flow (no traffic, no closures) |
| `city.water`, `city.bridges`, `city.depot(s)` | map details; `depot` is a zone id |
| `traffic` | `free_kmh`, `hour_factor[24]`, `type_congestion{poi name: 0..1}`, `bridge_congestion` (below) |
| `fleet` | `n_scooters`, `initial_zone[]`, `initial_battery[]` |
| `rules` | rider and battery rules (below) |
| `vans` | `capacity`, `speed_kmh`, `stop_min`, `per_scooter_min`, `reload_min`, `operations[]` = `{name, hour, vans, shift_min, for_hour}` |
| `events` | announced city events (below) |
| `incidents` | unannounced road incidents `{day, hour, minute, cells, name}`. **Policies must not read them:** they arrive through `replan()` only |
| `truth` | ride requests replayed by the evaluator, hidden zone factors, events. **Policies must not read it.** |

### Road graph and traffic

The van road network is a weighted graph over the city grid: land blocks and bridges, 8 neighbours,
no corner cutting through water. The weight of an edge is its **travel time**, and it depends on the
hour:

```
minutes(a → b) = km(a, b) / free_kmh × 60 × (1 + hour_factor[hour] × (cong[a] + cong[b]) / 2)
```

- `hour_factor`: 1.0 in the peaks 07–10 and 17–20, 0.35 in the daytime and late evening, 0 at night.
- `cong`: how jam-prone a block is — offices 1.0, metro 0.9, malls 0.7, nightlife 0.5, housing 0.3,
  parks 0.1, bridges 1.0.

At the peak an office block is twice as slow as at night. `bench.Roads(scenario)` gives these
travel times to every team:

- `tables(hour, blocked_cells)` → (minutes, km) between all zones, by Uniform-Cost Search;
- `path(a, b, hour, blocked_cells)` → the cells of the fastest road path, by A*;
- `bench.Clock(roads, start_hour, blocked)` → the travel time of a leg as a function of the minutes
  the van has already driven. Traffic changes while the van drives: a leg that starts at 06:55 uses
  the 06:00 weights, and one that starts at 07:05 uses the peak weights.

### Rules the evaluator applies

- **Requests:** every request is `[hour, minute, zone, dest, walk]`. The client takes the free
  scooter with the most battery in `zone`. If there is none and `walk = 1`, the client walks to the
  neighbouring zone (≤ 0.75 km) that has the most free scooters. Otherwise the request is **lost**.
  A policy never sees lost requests: demand is censored.
- **Rides:** a ride takes `2.5 + 3.2·km` minutes and uses `1 + 5·km` % battery, where
  `km = 1.25 · straight-line distance + 0.2`. A rented scooter becomes free again next hour, at the
  destination. Scooters below 15 % cannot be rented.
- **Charging:** at 23:00 every scooter below 40 % goes to the depot automatically (the brief:
  recharging is automatic). At the `deploy` operation (05:00) they are fully charged, and the policy
  routes them out.

### City events, incidents, quiet zones, depots, crew

- **`events`** (announced by the city, visible to policies): `road_closure` removes road cells for
  some days (`obs["blocked_cells"]`, `obs["road_km"]` and `obs["travel_min"]` already contain the
  detour); `construction` closes zones (`obs["closed_zones"]`): no rides start there, riders cannot
  park there, vans may pick scooters up there but must not drop any; `concert` brings an evening
  crowd. All of them are temporary, and the world returns to normal afterwards.
- **`incidents`** (unannounced, brief item 3): an accident blocks road cells `minute` minutes after an
  operation starts, while the vans are already driving. Every van that still has stops learns about it
  when it leaves its next stop, and the evaluator calls `policy.replan(obs, vans, op)` once. From then on
  all legs use the new network:
  - an unreachable stop is skipped;
  - a van that cannot be back before the end of its shift counts a violation;
  - quantities are cut to what is physically possible.

  To show what re-planning is worth, the evaluator also drives the same routes from the same state
  **without** re-planning and stores both results in `per_day[...]["incidents"]`.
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

A van starts at the depot at `op["hour"]` and must be back within `shift_min`:

```
time = Σ travel time of each leg (traffic of the moment the leg starts, today's closures)
       + stop_min per stop with pick/drop + per_scooter_min per scooter handled
       + reload_min per depot reload + drive back
```

The load must stay within `[0, capacity]` at all times. At most `vans` vans may be used per
operation. A pick must name scooters that are really in that zone and not charging.

**A van that breaks any rule on the announced network is rejected as a whole** (nothing it does
happens), and the evaluator counts a violation. During `deploy`, charged scooters that no van
delivers stay at the depot, where they are still available.

## Policy API

```python
class MyPolicy:
    def reset(self, scenario): ...                      # public scenario: no "truth", no "incidents"

    def deploy(self, obs, charged_ids, op):             # op = {"name": "deploy", "hour", "vans", "shift_min", "for_hour"}
        return [                                        # one list of stops per van
            [{"zone": 17, "drop": 8}, {"zone": 40, "drop": 2},
             {"zone": DEPOT, "reload": True}, {"zone": 41, "drop": 9}],
        ]                                               # a van starts empty and loads charged scooters at the depot

    def plan(self, obs, op):                            # other operations (day / night)
        return [[{"zone": 5, "pick": [12, 87, 140]}, {"zone": 9, "drop": 3}]]

    def replan(self, obs, vans, op):                    # optional: a road was blocked during the operation
        # vans[k] = {"van", "depot", "zone" (where it is now), "minute" (since the start),
        #            "onboard", "remaining": [stops]};  obs["blocked_cells"], obs["travel_min"] = new network
        return [new_remaining_stops for each van]       # or None: keep the old order

    def end_of_day(self, day_log): ...                  # learn from the day
```

`obs` contains:

- `day, hour, date, dow, day_kind`;
- per-scooter arrays `scooter_zone`, `battery`, `charging`, `available`, `collected_from`;
- `counts` (free scooters per zone) and `last_hour_trips`;
- the road network:
  - `road_km` (today's network at free flow);
  - `travel_min` and `travel_km` (fastest paths at this hour);
  - `blocked_cells`;
- `closed_zones`, `events`, `depots` and `quiet_now` (`{zone: limit}` for this hour).

`day_log` contains:

- `trips` (hour, minute, origin, dest, scooter, km, minutes);
- per hour, `supply` (free scooters per zone at the start of the hour) and `left` (free scooters at
  the end of the hour);
- `ops`, with the route sheet of every van (`sheets[].legs[]`: from, to, depart / arrive minute,
  minutes, km).

Both baselines in `bench.py` are short examples. `depot_routes()` is a ready nearest-neighbour
delivery router that respects all constraints, including traffic.

## Reference results

See `results/results.md` (`python run_all.py`) and `results/route_sheets.md` (`python route_sheets.py`).

Extra experiments with our agent:

- `run_events.py`: adaptation to city events;
- `run_features.py`: all 128 on/off combinations of 7 features + Shapley values;
- `run_fleet.py`: depot placement as a p-median problem; crew × capacity.

The scenarios are generated by `make_scenarios.py` (fixed seeds), from the city model in `../scooter_ai`.
