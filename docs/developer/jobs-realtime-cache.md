# Jobs, scheduler, realtime, cache

## Background jobs

Long work runs on the standard `long` queue. Short work runs on `short`. RouteWise adds no queue and no worker.

| Function | Queue | `job_id` | Started by |
|---|---|---|---|
| `planning.jobs.plan_day(plan_name, mode)` | long, 1,800 s | `rw_plan::{plan}` | `RoutePlan.plan_day`, `api.plan.run_days` |
| `planning.compare.compare_job(plan_name)` | long, 1,800 s | `rw_compare::{plan}` | `api.plan.compare_plans` |
| `planning.week_job.plan_week(depot, start, days)` | long, 3,600 s | `rw_week::{depot}::{start}` | `api.plan.plan_week` |
| `planning.jobs.redraw_roads(plan_name)` | short, 900 s | `rw_redraw::{plan}` | `api.plan.redraw_roads` |
| `roads.pins.find_pin(address)` | short | `rw_pin::{address}` | `pins.queue_lookup` |
| `customers.notify.send_sms(phone, text)` | short | | `customers.notify`, after commit, when `notify_sms` is on and SMS Settings has a gateway URL |

Every enqueue uses `deduplicate=True`. The plan jobs use `enqueue_after_commit=True`, so the worker sees the committed state.

A planning job commits, because it runs in a worker. On an error it rolls back, logs the error, calls `jobs.release`, commits, and sends `routewise_done` with status Failed.

`jobs.claim` sets the plan to Planning and stores `status_before_planning`, `planning_started_on` and `planning_job`. `jobs.release` ends a run that did not finish: a plan that was Planned or Published goes back to that status, other plans become Failed. So a failed re-plan of a published plan stays Published.

A plan is stuck (`jobs.is_stuck`) when it is in Planning for more than 120 s and its job is no longer queued or running, or when it is older than 3,720 s. `recover_if_stuck` releases it with "The planning run stopped before it finished. Please plan again." `cancel_plan` releases a plan at once when no job is alive.

`auto_publish=True` publishes the plan only after a successful run.

## Scheduler

| Cron | Function | What it does |
|---|---|---|
| `*/10 * * * *` | `roads.pins.find_missing_pins` | Looks up up to 20 missing pins of Open jobs. Needs `setup_complete`. |
| `*/15 * * * *` | `planning.auto.auto_plan_tomorrow` | First calls `jobs.recover_stuck_plans`. Then, when `setup_complete` and `auto_plan` are on and the time is past `auto_plan_time`, it plans tomorrow for each depot that has no holiday and only a Draft or Failed plan without routes (or none). A Failed plan is tried again after one hour. Each depot is a separate `plan_day` job with `auto_publish` from Settings. |
| `0 3 1 * *` | `api.traffic.refresh_monthly` | Fetches typical traffic from HERE or Google, when that mode is on and a key is saved |

## Realtime events

| Event | Room | Data | Sent by |
|---|---|---|---|
| `routewise_progress` | Route Plan document | `{plan, phase, pct, elapsed}` | `jobs.Progress` |
| `routewise_done` | Route Plan document | `{plan, status, before}` | `jobs.Progress.done` |
| `routewise_plan_updated` | Route Plan document | `{plan, revision, by}` | `api.edit._announce` |
| `routewise_stop_status` | Route Plan document | `{route, seq, job, status}` or `{route, late}` | `api.tech` |
| `routewise_route_changed` | The technician's user | `{plan}` | `RoutePlan.publish` |
| `routewise_alternatives` | Route Plan document | `{plan, phase}`, then `{plan, summary}` or `{plan, error}` | `compare._announce` |
| `routewise_week` | The user who started it | `{depot, start, phase, pct}`, then `{status, plans}` or `{status, error}` | `week_job._send` |

The Dispatch screen joins the room of the plan on screen with `doc_subscribe`. While a plan run is in progress it also polls `get_board` every 3 s, in case it misses an event.

Phases: `collect`, `roads`, `solve`, `save`, `draw`.

## Cache keys

Every RouteWise key starts with `rw:` and has a TTL.

| Key | Content | TTL |
|---|---|---|
| `rw:mx:{engine}:{profile}:{version}:{origin}` | Road time pairs (hash) | 30 days |
| `rw:leg:{engine}:{profile}:{version}:{a}:{b}` | Leg shape | 30 days |
| `rw:geocode:{source}:{query}:{country}:{limit}` | Address search result | 7 days |
| `rw:pos:{route}` | Last technician position | 15 minutes |
| `rw:track:{ip}` | Tracking page loads of one IP address (limit 30 a minute) | 1 minute |
| `rw:cancel:{plan}` | Cancel flag for a plan run | 10 minutes |
| `rw:alt:{plan}:list`, `rw:alt:{plan}:{index}` | Compare plans results | 1 hour |
| `rw:google:elements:{YYYY-MM}` | Google matrix elements this month | 45 days |
| `rw:google:tiles:{YYYY-MM}` | Google map tiles this month | 45 days |

Do not cache large objects. Do not add a key without a TTL.
