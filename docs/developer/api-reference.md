# API reference

Every endpoint is a whitelisted method, called as `/api/method/<dotted path>`. Each one declares its HTTP methods and type hints, and checks permission. Ids from the client are checked to be plain strings, because a dict in a Frappe filter acts as a filter.

## Board (`routewise.api.board`)

| Method | HTTP | Arguments | Returns |
|---|---|---|---|
| `get_board` | GET | `plan` | The plan, routes with stops and shapes, not planned, technicians, jobs, traffic, attribution |
| `depots` | GET | | Depots the user can read |
| `open_plan` | POST | `date`, `depot` | The plan name for the day. Makes the plan when missing. |
| `day_strip` | GET | `start`, `days` (default 14), `depot` | Per day: jobs, hours used, plan state, holiday |

## Plan runs (`routewise.api.plan`)

| Method | HTTP | Arguments | Notes |
|---|---|---|---|
| `run` | POST | `plan`, `mode` = full, replan, fill | Calls `RoutePlan.plan_day`. Refuses a full run on a published plan, and a run while Planning. |
| `cancel` | POST | `plan` | Sets `rw:cancel:{plan}`. The solver callback stops the search. |
| `publish` | POST | `plan` | Publishes new and changed routes, emails technicians |
| `unlock_all` | POST | `plan` | Clears every lock on the plan |
| `set_style` | POST | `plan`, `style`, `weights` (Custom only) | Saves the style on this plan |
| `run_days` | POST | `depot`, `dates` (list, max 31) | Makes and queues a plan for each listed day with no plan, a Draft, or a Failed one |
| `redraw_roads` | POST | `plan` | Queues `jobs.redraw_roads` on the `short` queue |
| `compare_plans` | POST | `plan` | Queues Compare plans. Result in `routewise_alternatives`. |
| `alternatives` | GET | `plan` | The last comparison (one hour), or null |
| `plan_week` | POST | `depot`, `start`, `days` (2..7, default 3) | Queues Plan week. Needs create permission on Route Plan. |

## Edits (`routewise.api.edit`)

Every edit takes `revision`. A stale revision raises `EditError`. A rule break returns `{ok: false, blocked: [{code, job, technician, detail}]}`. A success returns `{ok: true, revision, delta_drive_min, changed}` and publishes `routewise_plan_updated`.

| Method | HTTP | Arguments |
|---|---|---|
| `move_jobs` | POST | `plan`, `revision`, `jobs`, `to_technician`, `position` (-1 = best), `force` |
| `remove_jobs` | POST | `plan`, `revision`, `jobs` |
| `set_locked` | POST | `plan`, `revision`, `jobs`, `locked` |
| `best_position` | GET | `plan`, `job`, `technician` (optional). Returns `{ok, technician, position, extra_min}` or `{ok: false, blocked}`. |
| `undo` | POST | `plan`, `revision` |
| `redo` | POST | `plan`, `revision` |
| `apply_alternative` | POST | `plan`, `index`, `revision` |

`force` works only for System Manager and RouteWise Manager.

## Technician app (`routewise.api.tech`)

Every call is limited to the caller's own route. A caller without an active Technician record gets a PermissionError.

| Method | HTTP | Arguments | Notes |
|---|---|---|---|
| `get_my_route` | GET | `date` (optional) | Today's published route, or the next one. `changed` is true when not acknowledged. |
| `update_stop_status` | POST | `route`, `seq`, `status`, `at`, `note` | Status: On the way, Arrived, Done, Could not do. Safe to repeat. Updates the stop and the job. Publishes `routewise_stop_status`. |
| `running_late` | POST | `route`, `seq`, `minutes` | Sets `late_min` |
| `acknowledge_route` | POST | `route` | Sets `acknowledged_on` |
| `add_proof` | POST | `route`, `seq`, `kind`, `data`, `key`, `signed_by` | `kind` is `photo` or `signature`. `data` is a JPEG or PNG as base64 or a data URL, 3 MB at most. Safe to repeat with the same `key`. |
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
| `test_roads` | POST | `road_engine`, `engine_url`, `api_key`, `points` | Tests a service without saving it, returns a route to draw |
| `clear_road_times` | POST | | Raises `road_data_version` |
| `search_address` | GET | `q`, `limit` | Address search |
| `apply_template` | POST | `name` | Adds a trade template's skills and job types |
| `employees_to_import` | GET | | Employees that are not technicians |
| `create_technicians` | POST | `rows` | Makes technicians and invites their users |
| `save_depot` | POST | `name`, `lat`, `lng`, `address_text` | Makes or updates a depot and its address |
| `complete` | POST | | Sets `setup_complete` |

## Other

| Method | HTTP | Notes |
|---|---|---|
| `routewise.api.health.health_check` | GET | The checks on the Ready step: roads, traffic, counts, each with a fix |
| `routewise.api.maps.get_map_config` | GET | Map provider, styles, browser key, tile limit |
| `routewise.api.maps.report_tiles` | POST | `count`: Google tiles the browser loaded. Returns `{used, limit, allowed}`. |
| `routewise.api.traffic.update_traffic` | POST | Fetches typical traffic from HERE or Google now |
| `routewise.api.traffic.save_traffic` | POST | Saves the traffic mode and periods |
| `routewise.api.board.tracking_link` | GET | `job`: the URL of the customer's tracking page. Needs read permission on the job. |
| `routewise.api.insights.summary` | GET | `start`, `end`, `depot`: totals, days and technicians for published routes. 92 days at most. Needs read permission on Route Plan. |
| `routewise.api.sources.create_jobs_from_sales_order` | POST | `sales_order`: one job per item line. Safe to repeat. |

## Document methods

`RoutePlan` has whitelisted controller methods, used by the Desk form and by `api/plan.py`:

| Method | What it does |
|---|---|
| `plan_day(mode)` | Checks write permission and the mode, sets status Planning, queues `jobs.plan_day` |
| `cancel_plan()` | Sets the cancel flag |
| `publish()` | See `api.plan.publish` |
| `unlock_all()` | See `api.plan.unlock_all` |

## Public page

`/track/<token>` (`www/track.py`) needs no login. `customers/tracking.py` finds the job by its `tracking_token` and returns only what a customer may know: status, day, arrival window, the technician's first name and the number of visits before this one. A link is refused 7 days after the job date.
