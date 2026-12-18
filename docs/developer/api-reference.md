# API reference

Every endpoint is a whitelisted method, called as `/api/method/<dotted path>`. Each one declares its HTTP methods and type hints, and checks permission. The code checks that ids from the client are plain strings, because a dict in a Frappe filter acts as a filter.

## Board (`routewise.api.board`)

| Method | HTTP | Arguments | Returns |
|---|---|---|---|
| `get_board` | GET | `plan` | The plan, routes with stops and shapes, not planned, technicians, jobs, traffic, attribution |
| `depots` | GET | | Depots the user can read |
| `open_plan` | POST | `date`, `depot` | The plan name for the day. Makes the plan when missing. |
| `day_strip` | GET | `start` (default today), `days` (default 14, at most 62), `depot` | Per day: jobs, hours used, plan state, holiday |

## Plan runs (`routewise.api.plan`)

| Method | HTTP | Arguments | Notes |
|---|---|---|---|
| `run` | POST | `plan`, `mode` = full, replan, fill | Calls `RoutePlan.plan_day`. Refuses a full run on a published plan, and a run while Planning. |
| `cancel` | POST | `plan` | Sets `rw:cancel:{plan}`. The solver callback stops the search. |
| `publish` | POST | `plan` | Publishes new and changed routes, emails technicians |
| `unlock_all` | POST | `plan` | Clears every lock on the plan |
| `set_style` | POST | `plan`, `style`, `weights` (Custom only) | Saves the style on this plan |
| `run_days` | POST | `depot`, `dates` (a list or a JSON list of date strings, the first 31 are used) | Makes and queues a plan for each listed day with no plan, a Draft, or a Failed one. Returns the started plans. Not a list: "Dates must be a list." Needs create permission on Route Plan. |
| `redraw_roads` | POST | `plan` | Queues `jobs.redraw_roads` on the `short` queue |
| `compare_plans` | POST | `plan` | Queues Compare plans. Result in `routewise_alternatives`. |
| `alternatives` | GET | `plan` | The last comparison (one hour), or null |
| `plan_week` | POST | `depot`, `start`, `days` (default 3, clamped to 2..7) | Queues Plan week. Needs create permission on Route Plan. An unknown depot: "Depot not found." |

## Edits (`routewise.api.edit`)

Every edit takes `revision`. A stale revision raises `EditError`. A rule break returns `{ok: false, blocked: [{code, job, technician, detail}]}`. A success returns `{ok: true, revision, delta_drive_min, changed}` and publishes `routewise_plan_updated`.

| Method | HTTP | Arguments |
|---|---|---|
| `move_jobs` | POST | `plan`, `revision`, `jobs`, `to_technician`, `position` (default -1 = best), `force` (default false) |
| `remove_jobs` | POST | `plan`, `revision`, `jobs` |
| `set_locked` | POST | `plan`, `revision`, `jobs`, `locked` (default true) |
| `best_position` | GET | `plan`, `job`, `technician` (optional). Returns `{ok, technician, position, extra_min}` or `{ok: false, blocked}`. |
| `undo` | POST | `plan`, `revision` |
| `redo` | POST | `plan`, `revision` |
| `apply_alternative` | POST | `plan`, `index`, `revision` |

`force` works only for System Manager and RouteWise Manager.

## Technician app (`routewise.api.tech`)

Every call is limited to the caller's own published route. A caller without an active Technician record gets a PermissionError.

The stop methods take `route` and `seq`, or `job`. With `job`, the server finds the stop of that job on the caller's published route. The offline queue sends `job`, so a queued update still reaches its stop after a dispatcher edits the route. A job on another route or on an unpublished route: "This job is no longer on your route."

| Method | HTTP | Arguments | Notes |
|---|---|---|---|
| `get_my_route` | GET | `date` (optional) | Today's published route, or the next one. `changed` is true when not acknowledged. |
| `update_stop_status` | POST | `route`, `seq`, `status`, `at` (the tap time), `note`, `job` | Status: On the way, Arrived, Done, Could not do. The status only moves forward. A repeat returns `{ok, repeat}`. A backward step returns `{ok, ignored, status}` and changes nothing. Updates the stop and the job. Done with an empty note keeps the job notes. Publishes `routewise_stop_status`. Sends the customer message for On the way and Done. |
| `running_late` | POST | `route`, `seq`, `minutes` (0..240), `job` | Sets `late_min`. Publishes `routewise_stop_status`. |
| `acknowledge_route` | POST | `route` | Sets `acknowledged_on` |
| `add_proof` | POST | `route`, `seq`, `kind`, `data`, `key`, `signed_by`, `job` | `kind` is `photo` or `signature`. `data` is a JPEG or PNG as base64 or a data URL, 3 MB at most, 8 photos per job. Safe to repeat with the same `key`. |
| `report_position` | POST | `route`, `lat`, `lng` | Today's route only. Kept in the cache for 15 minutes (`rw:pos:{route}`). Publishes `routewise_position`. |

## Pins (`routewise.api.geo`)

| Method | HTTP | Arguments | Notes |
|---|---|---|---|
| `get_pin` | GET | `doctype`, `name` | Address, Depot, or Technician. A Service Job uses its address. |
| `set_pin` | POST | `doctype`, `name`, `lat`, `lng` | Sets a Manual pin, and copies it to jobs at that address |
| `find_pin_now` | POST | `address` | Geocodes at once |

## Setup (`routewise.api.setup`)

Every method needs RouteWise Manager or System Manager (`permissions.require_manager`), except `search_address`, which needs read permission on Depot.

| Method | HTTP | Arguments | Notes |
|---|---|---|---|
| `get_state` | GET | | Settings (passwords as hints only), counts, templates, step state |
| `save_settings` | POST | `values`, `step` | Saves only the editable fields |
| `test_roads` | POST | `road_engine`, `engine_url` (default empty), `api_key` (default empty: the saved key), `points` | Tests a service without saving it. Tries one time, with no retries, so it answers inside one web request. Returns `{ok, shape, minutes, km}` or `{ok: false, message}`. A test of the saved engine also updates the road status. |
| `clear_road_times` | POST | | Raises `road_data_version` |
| `search_address` | GET | `q`, `limit` (default 5) | Search-as-you-type. Never uses the public Nominatim server. When no service answers, throws "The address search service did not answer. Try again, or enter the pin on the map." |
| `apply_template` | POST | `name` | Adds a trade template's skills and job types |
| `employees_to_import` | GET | | Employees that are not technicians |
| `create_technicians` | POST | `rows` | Makes technicians and invites their users |
| `save_depot` | POST | `name`, `lat`, `lng`, `address_text` | Makes or updates a depot and its address |
| `complete` | POST | | Sets `setup_complete` |

## Other

| Method | HTTP | Notes |
|---|---|---|
| `routewise.api.health.health_check` | GET | The checks on the Ready step: roads, traffic, outgoing email, depot, skills, technicians with a login, job pins, holidays. Each has a fix link. |
| `routewise.api.maps.get_map_config` | GET | Map provider, styles, browser key, tile limit. RouteWise users only. |
| `routewise.api.maps.report_tiles` | POST | `count`: Google tiles the browser loaded, at most 5000 per report. Rate limit 120 calls in 60 s. RouteWise users only. Returns `{used, limit, allowed}`. |
| `routewise.api.traffic.update_traffic` | POST | `key` (default empty: the saved key). Fetches typical traffic from HERE or Google now. Manager only. |
| `routewise.api.traffic.save_traffic` | POST | `mode`, `step` (default "60"), `weekdays_only` (default 1), `key` (default empty), `periods` (Manual mode: rows with `from`, `to`, `factor`). Manager only. |
| `routewise.api.board.tracking_link` | POST | `job`: the URL of the customer's tracking page. Makes and saves the token on first use. Later calls return the same link. Needs read permission on the job. |
| `routewise.api.insights.summary` | GET | `start`, `end`, `depot` (all optional): totals, days and technicians for published routes. A longer range than 92 days: "Pick a range of 92 days or less." Needs read permission on Route Plan. |
| `routewise.api.sources.create_jobs_from_sales_order` | POST | `sales_order`: one job per item line. Safe to repeat. A draft order: "Submit the Sales Order first." |
| `routewise.www.routewise.get_context_for_dev` | POST | Guest allowed. Returns the `boot` object for the Vite dev server. Works only with `developer_mode`. Else it throws "This method is only meant for developer mode". |

## Document methods

`RoutePlan` has whitelisted controller methods, used by the Desk form and by `api/plan.py`:

| Method | What it does |
|---|---|
| `plan_day(mode)` | Checks write permission and the mode, sets status Planning, queues `jobs.plan_day` |
| `cancel_plan()` | Sets the cancel flag |
| `publish()` | See `api.plan.publish` |
| `unlock_all()` | See `api.plan.unlock_all` |

## Public page

`/track/<token>` (`www/track.py`) needs no login. `customers/tracking.py` finds the job by its `tracking_token` and returns only what a customer may know: status, day, arrival window, the technician's first name and the number of visits before this one. A link is refused 7 days after the job date. One IP address may load 30 tracking pages a minute.
