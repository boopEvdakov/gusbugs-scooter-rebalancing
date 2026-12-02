# Map app + test API

A full-screen map application (`docs/app.html`) and a small HTTP API around the benchmark evaluator.
Python standard library plus numpy. No other dependencies.

```bash
python server/app.py              # http://127.0.0.1:8000/app.html , API index at /api
python server/test_api.py         # smoke test of every endpoint (server must be running)
PORT=8080 python server/app.py    # another port
```

Data (user maps, complaints, telemetry) is stored in `server/data/`. This folder is git-ignored.
Simulations run in two worker processes, so the server stays responsive while a job runs.

## The app

- **Карта** (Map): open a benchmark template (`easy / medium / hard`) or a saved map. You can also create a new N×N map (blank or with a river), save it to the API, or export / import JSON.
- **Редактор** (Editor): brushes for block types and objects.
  - Block types: housing, metro, offices, mall, park, bars, water, bridge.
  - Objects: depot, school, hospital, tourist square, theatre, construction, bridge repair, concert. Events have a day range.
  - Controls: the mouse wheel zooms; drag to pan.
- **Фичи агента** (Agent features): NN, ACO, UCB exploration, simulated-annealing routes, city events, quiet zones, rider bonus (with the amount in ₽), holiday rules, complaints.
- **Парк фургонов** (Van fleet): van capacity, crew of 1–2, and vans and shift length for every dispatch window.
  - **Подобрать базы** (Find depots): p-median depot placement by Simulated Annealing, weighted by where the agent's vans stop. Every option is simulated again and shown with its km and ₽ per day compared with the current depots; "взять" puts it on the map.
- **Город и спрос** (City and demand):
  - fleet size, demand level, number of days, demand seed;
  - the share of lost riders who complain;
  - hidden zone factors;
  - comparison: with "no rebalancing", or with "agent with all features" (switch features off to see what they are worth on this map), or none.
- **Жалобы / телеметрия** (Complaints / telemetry):
  - "Complaint" mode: clicking a block posts a complaint to the API.
  - Test telemetry: sends a random fleet, 45% of it clustered in one block. Scooters per block are then drawn on the map, with battery, trips by hour and complaints.
  - "План сейчас" (Plan now): van routes for the latest telemetry.
- **▶ Симулировать** (Simulate): runs the agent and the baseline on the map. It shows a KPI panel and an hour-by-hour replay of the scooters, lost riders, van routes on the streets and bonus zones.

URL parameters: `?map=hard`, `?days=3`, `?run` (start a simulation at once), `?job=<id>&day=1&hour=10` (open a finished simulation), `?depjob=<id>` (open a finished depot search).

## Endpoints

| Method and path | Body / query | Answer |
|---|---|---|
| `GET /api` | | list of endpoints |
| `GET /api/health` | | `{ok, jobs, time}` |
| `GET /api/maps` | | templates + user maps |
| `GET /api/maps/{id}` | | map JSON |
| `POST /api/maps` | map JSON | `201 {id}`, or `400` with the validation errors |
| `PUT /api/maps/{id}` · `DELETE /api/maps/{id}` | map JSON | `{id}` · `{deleted}` |
| `POST /api/simulate` | `{map_id or map, settings, features, policy_kwargs, params, seed, baseline}` | `202 {job_id}`; `baseline` is `none` (no rebalancing), `full` (agent with all features) or `null` |
| `POST /api/depots/optimize` | `{map_id or map, settings, seed, max_depots}` | `202 {job_id}`; result: current depots and the best 1..max_depots placements with served %, km/day, profit/day and savings |
| `GET /api/jobs/{id}` | `?result=0` skips the large result | `{status: queued, running, done or error, seconds, result}` |
| `POST /api/feedback` | `{map_id, cell:[r,c], type, text, hour}` | `201` complaint; `400` if the cell is water |
| `GET /api/feedback?map_id=` | | complaints of a map |
| `POST /api/telemetry` | `{map_id, scooters:[{id, cell, battery, charging}], trips:[{origin, dest, minutes, hour}]}` | `201` |
| `GET /api/stats?map_id=` | | scooters by cell, battery, trips by hour, complaints |
| `POST /api/plan` | `{map_id, op, hour, vans, shift_min, crew}` | van routes for the latest telemetry, checked against the evaluator's hard constraints |

The complaint `type` is one of `no_scooter`, `parking_mess`, `broken` or `other`. The `op` of a plan is one of `morning`, `day`, `night` or `deploy`.

### Map format

```json
{"name": "Town", "size": 8,
 "cells": ["RRRRWRRR", "RTRRWRMR", "RRBB=RRR", "..."],
 "depots": [[7, 0]],
 "sensitive": [{"type": "school", "name": "School", "cell": [1, 1], "start_hour": 7, "end_hour": 16, "cap": 0}],
 "events": [{"type": "construction", "name": "Works", "cells": [[3, 2]], "start": 1, "end": 2}],
 "settings": {"days": 3, "scooters": 120}}
```

Cell codes:

| Code | Meaning |
|---|---|
| `R` | housing |
| `T` | metro |
| `B` | offices |
| `M` | mall |
| `P` | park |
| `N` | bars |
| `W` | water |
| `=` | bridge |

Event types: `construction`, `road_closure` (on a bridge cell) and `concert`. Quiet-zone types: `school`, `hospital`, `tourist` and `culture`.

### How complaints reach the agent

- Generated complaints: in a simulation, a share `complaint_rate` of lost riders files a complaint. API complaints of the map are added to them.
- `no_scooter`: the agent reads it as a sign of hidden demand. It adds need to that zone at that hour, and the signal decays day by day.
- `parking_mess`: a soft parking cap of 3 scooters in that zone, which also decays.
- Visibility: the policy sees only the public part of the scenario (`bench.public_scenario`) and a filtered day log, so it never sees the true demand.
