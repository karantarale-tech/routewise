# Roads and maps

Everything that talks to a road, geocoding, or traffic service is in `routewise/roads/`. The planner and the APIs use these modules. The browser never calls the services.

## The engine interface (`roads/base.py`)

```python
class RoadEngine:
    name: str
    max_pairs = 2500                      # matrix block size
    draws_routes = True                   # False: lines are straight (Google without lines)
    def matrix(self, sources, targets, profile) -> (seconds[][], metres[][])
    def route(self, points, profile) -> [Leg(shape, sec, m, steps)]
    def snap(self, point, profile) -> distance_m
    def check(self) -> message
```

Points are `(lat, lng)` tuples. `profile` is `car` or `truck`. An unreachable pair is `None`, which the matrix builder turns into `UNREACHABLE` (10⁶ s).

Errors:

- `RoadError`: the request failed. The caller falls back to estimates.
- `DailyLimitError` (subclass): the service refuses for the rest of the day. Retries stop at once.

## Adapters

| Module | Service | Notes |
|---|---|---|
| `openrouteservice.py` | OpenRouteService, hosted or self-hosted | `driving-car` or `driving-hgv`. 4 attempts (`ATTEMPTS`) with a pause on 429, 502, 503, 504, and network errors. The daily limit is read from the response. 401 and 403 mean a bad key. |
| `valhalla.py` | Valhalla | `sources_to_targets`, `route` (polyline6 + maneuvers), `locate`. Costing `auto` or `truck`. The vehicle height and weight are not sent. No engine uses them yet. |
| `osrm.py` | OSRM | One profile per server. Trucks get the same times. |
| `google.py` | Google Routes API | Times without traffic (cheapest tier). 4 attempts. Every element goes through `google_meter.Meter`, which stops at `google_monthly_limit`. Lines only when `google_draw_routes` is on. The base address is fixed (`BASE`). `factory` never passes `engine_url`, so the key goes only to Google. |
| `estimate.py` | Straight line | `Estimator(average_speed_kmh, road_factor)`. The fallback, always labeled "estimate". |

`factory.get_engine(settings)` builds the configured engine, or returns None for "Estimates only". `factory._limit` applies `max_matrix_pairs` from Settings: Valhalla, OSRM and OpenRouteService take the value as it is. Google takes it only when it is lower than its own block size (625 elements per request).

`api.setup.test_roads` calls `_one_attempt` on the engine. It sets `attempts = 1`, so a test answers inside one web request.

## Road matrix (`roads/matrix.py`)

`MatrixBuilder(engine, cache_prefix, estimator).build(points, profile)`:

1. Reads every origin's cached row from Redis.
2. Collects the missing pairs.
3. Asks the engine in blocks of at most `max_pairs` pairs.
4. Saves the new pairs to the cache.
5. Fills the pairs the engine could not give with the estimator, and counts them.

The result has `seconds`, `metres`, `estimated_pairs`, and `errors`. When there are no estimates, `roads/status.learn_estimates` updates the estimator's speed and detour factor from the real answers.

## Caches (`roads/cache.py`, `route_shapes.py`)

| Key | Type | Content | TTL |
|---|---|---|---|
| `rw:mx:{engine}:{profile}:{data_version}:{origin}` | Redis hash | field = target point, value = `sec,m` | 30 days |
| `rw:leg:{engine}:{profile}:{data_version}:{a}:{b}` | string | JSON leg: shape, sec, m, steps | 30 days |

Points in keys are rounded to 5 decimals. `factory.cache_prefix` builds the `{engine}:{profile}:{data_version}` part. `factory.clear_road_times` raises `road_data_version`, so every old key is ignored.

## Leg shapes (`roads/route_shapes.py`)

`LegShapes(engine, prefix, estimator).legs(points, profile)` returns one `Leg` per consecutive pair, plus a flag per leg that says it is an estimate. Cached legs are used first. For the rest, one `route` call with all waypoints fills every leg. On failure, the leg is a straight line.

## Road health (`roads/status.py`)

`status.record(ok, message)` saves `roads_ok`, `roads_message`, and `roads_checked_on` after each matrix build. The setup page shows them, so no extra request is needed to show road health.

## Address search (`roads/geocode.py`)

Search with OpenRouteService, Photon, or Nominatim, set by `geocoder`. **Automatic** tries OpenRouteService, then Photon, then Nominatim when OpenRouteService is the road engine and has a key. Otherwise it tries Photon, then Nominatim. A fixed choice falls back to Nominatim. Results are cached under `rw:geocode:{source}:{query}:{country}:{limit}` for 7 days.

- `search(..., typing=True)` is search-as-you-type from the setup page. It drops the public Nominatim server, whose usage policy forbids it. With `geocoder_url_override` set, your own server is used.
- When no service answers, `search` raises `GeocoderDown`. `api.setup.search_address` turns it into "Address search is not available".

## Map pins (`roads/pins.py`)

| Entry | Trigger | What it does |
|---|---|---|
| `on_address_validate` | `doc_events` Address `validate` | A hand edit of the pin sets `rw_pin_status = Manual`. A changed address line clears a non-manual pin and queues a lookup, but only for addresses RouteWise uses. |
| `queue_lookup(address)` | Called above | Enqueues `find_pin` with a `job_id` per address. |
| `find_pin(address)` | Background job | Geocodes the address and sets the pin as `Found`, or `Not found` when no result matches. On `GeocoderDown`, the pin stays `Not set`, so the next scheduled run tries again. |
| `find_missing_pins(limit=20)` | Scheduler, every 10 minutes | Looks up the addresses of Open jobs without a pin whose status is Not set, 20 at a time. Runs only after `setup_complete`. Stops early when no geocoder answers. |

"Used by RouteWise" means the address is on a Service Job, a Depot, or a Technician home (`USED_BY`). Other addresses are never sent to a search service.

`api/geo.py` gives the pin page `get_pin`, `set_pin`, and `find_pin_now`. `set_pin` copies the pin to every job that uses the address.

## Traffic

| Module | Role |
|---|---|
| `planning/traffic.py` | `TrafficProfile`: sorted periods `(start, end, factor)`, factors clamped to 1.0..3.0. `factor_at`, `drive(depart, free)`, `average(start, end)`. Pure Python. |
| `roads/here_traffic.py` | Typical slow-downs from HERE Matrix Routing, by sampling a small matrix at each time step. |
| `roads/google_traffic.py` | The same with the Google Routes API and traffic-aware requests. |
| `api/traffic.py` | `update_traffic`, `save_traffic`, and `refresh_monthly` (scheduler, 03:00 on the 1st). The answer replaces `traffic_periods`. Neighbouring steps with the same factor are joined. |

The solver uses `Problem.traffic_factor(tech)`, the average factor of the shift. `timing.time_route` uses the factor at each real departure time, and repair removes jobs that no longer fit.

## Base map (`api/maps.py`, `frontend/src/lib/basemap.js`)

- `get_map_config` returns the provider, styles, and the Google browser key. It and `report_tiles` refuse users without a RouteWise role (`check_app_permission`).
- OpenFreeMap is the default. Styles: Positron, Liberty, Bright (light), Dark, Fiord (dark). `tile_style_url_override` sets any style URL.
- Google 2D tiles load directly in the browser, because Google's terms forbid caching or proxying. The browser counts tiles in `transformRequest` and calls `report_tiles`. The month's count is in `rw:google:tiles:{YYYY-MM}`. At `google_tiles_monthly_limit`, every map falls back to OpenFreeMap.
- `RouteWiseSettings.validate` and `map_config` refuse to use the server key as the browser key.
- MapLibre's own attribution is off. `BasemapAttribution` draws it for both providers. Never show a base map without its attribution.

The Google matrix count is `rw:google:elements:{YYYY-MM}`, kept 45 days.
