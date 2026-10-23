# Planning engine

The planner lives in `routewise/planning/`. This page follows one plan run from the database to the saved routes.

## 1. Collect (`collect.py`)

`collect(plan, settings)` returns a `Collected`:

| Attribute | Content |
|---|---|
| `problem` | The `Problem` |
| `points` | `[(lat, lng)]`. A location index is a position in this list. |
| `early` | `NotPlanned` found while collecting, for example `NO_PIN` |
| `notes` | `{technician: note}` shown on the plan |

`Collector` steps:

1. **Technicians.** The plan's `technicians` rows with `include` on, or every active technician of the depot. A technician is skipped when inactive or on a holiday (technician list, then depot list, then the Settings list).
2. **Hours.** The plan row's hours win, then the technician's own hours when `custom_hours` is on, then Settings.
3. **Unavailability.** Unavailability records and approved HRMS leave cut time from the start or the end of the shift. A half-day leave is the second half of the shift. A gap in the middle of the day is only noted.
4. **Vehicle.** `Vehicle Type.road_profile` gives the profile (`car` or `truck`) and `speed_factor`.
5. **Places.** Start and end are the depot, or the home pin when `start_from` / `end_at` is Home.
6. **Jobs.** Jobs with `job_date` = plan date, or already on this plan, in a plannable status. `_belongs_here` skips a job that is on another day's plan. A job of another depot is skipped. A job with no pin becomes `NO_PIN`.
7. **Locks.** A locked or started job on this plan gets `locked_to` = its technician.
8. **Due boost.** 1 on the due date, 2 after it.
9. **Weights.** The preset of `planning_style`, or the plan's five weights for Custom, clamped to 0..10.
10. **Time limit.** `plan.time_limit_sec`, or `units.auto_time_limit(jobs, techs)` = `min(120, max(10, round(8 + 0.35·jobs + 0.5·techs)))`.
11. **Traffic.** `traffic_profile(settings, day)`, or None when traffic is off or the day is a weekend with `traffic_weekdays_only`.
12. **Existing routes.** `existing_routes()` returns the locked order per technician and the current order (the warm start).

Locations are rounded to 5 decimals, so two jobs at the same place share one index.

## 2. Road matrices (`session.fetch_matrices`)

For each profile in use, `roads/matrix.MatrixBuilder.build(points, profile)` returns `seconds[][]` and `metres[][]`. It reads cached pairs first, asks the road service only for missing pairs, in blocks, and fills failures with the estimator. The result says whether any pair is an estimate. See [Roads and maps](roads-and-maps.md).

The return value is the plan's `road_source`: `Roads`, `Times only` (Google without lines), or `Partly estimated`.

## 3. Checks (`checks.py`)

`filter_jobs(problem)` runs `JobCheck` on every job and returns `(plannable, dropped)`. `JobCheck.run` sets `job.allowed`, the list of technician ids that may do the job:

| Order | Check | Reason when it fails |
|---|---|---|
| 1 | Technicians on the job's `days` (Plan week). All technicians when `days` is None. | `NOBODY_WORKING` |
| 2 | Technicians with every skill | `NO_SKILL` |
| 3 | And the vehicle type | `NO_VEHICLE` |
| 4 | When `locked_to` is set, only that technician | |
| 5 | A road from the start and back to the end (`< UNREACHABLE` = 10⁶ s) | `NO_ROAD` |
| 6 | The job alone fits in the shift plus overtime, inside its window | `OUTSIDE_HOURS` or `DOES_NOT_FIT` |

## 4. The OR-Tools model (`solver.py`)

`solve(problem, jobs, progress, should_cancel)` builds an `OrToolsSolver`.

### Nodes and vehicles

- One vehicle per `Technician` in `problem.techs`.
- Nodes `0 … T-1` are the start points, `T … 2T-1` the end points, `2T …` the jobs.
- `RoutingIndexManager(n_nodes, T, starts, ends)`.

### Costs and time

| Part | How |
|---|---|
| Travel matrix | `seconds[profile]` indexed by the node locations, × `speed_factor` × the average traffic factor of the shift. Vehicles with the same (profile, speed factor, traffic factor) share one matrix. |
| Time dimension | `AddDimensionWithVehicleTransits`: per-vehicle transit matrix = travel + service time of the from-node. Slack and capacity = 86,400 s. |
| Arc cost | Per vehicle, `RegisterTransitMatrix(travel × w.driving + extra)`. `extra` on arcs into a job node = `preferred_cost` when the job's preferred technician is another person, plus `day_cost(job, tech.day)`. |

### Hard rules

| Rule | OR-Tools call |
|---|---|
| Allowed technicians | `VehicleVar(job).SetValues([-1, *allowed])` |
| Time window | `CumulVar(job).SetRange(window)` |
| Shift start | `CumulVar(Start(v)).SetRange(shift_start, shift_start)` |
| Shift end + overtime | `CumulVar(End(v)).SetMax(shift_end + max_overtime)` |
| Break | `FixedDurationIntervalVar(earliest, latest, duration)` + `SetBreakIntervalsOfVehicle` with the service time per routing **index** |
| Max jobs | A `Count` dimension with per-vehicle capacity |
| Locked order | `CumulVar(a) <= CumulVar(b)` for each pair of locked jobs in order |
| Optional jobs | `AddDisjunction([job], drop_penalty)` |

### Soft goals

| Goal | OR-Tools call | Weight |
|---|---|---|
| Less driving | Arc cost | `w.driving` |
| Important jobs first | Disjunction penalty: `max(w.important, 1) × priority_factor × 7200` | `w.important` |
| Avoid overtime | `SetCumulVarSoftUpperBound(End(v), shift_end, 2 × w.overtime)` | `w.overtime` |
| Share work evenly | `SetCumulVarSoftUpperBound(End(v), fair_end, w.even)` where `fair_end` = shift start + total service ÷ technicians | `w.even` |
| Preferred technician | Arc cost `w.preferred × 600` into the job | `w.preferred` |
| Plan week: earliest day | Arc cost `day × 14,400 × priority_factor` into the job | fixed |

`priority_factor` = Low 1, Normal 3, High 8, Urgent 50, after the due boost, capped at 50. A locked job uses 500.

### Search

- First solution: `PARALLEL_CHEAPEST_INSERTION`.
- Improvement: `GUIDED_LOCAL_SEARCH` until `problem.time_limit`.
- Warm start: `ReadAssignmentFromRoutes` from `problem.initial_routes` (Re-plan).
- A solution callback reports progress at most every 1.5 s, and calls `FinishCurrentSearch` when `should_cancel()` is true. The best solution so far is then used.

### Result

`_extract` reads the job order per vehicle. `_to_solution` then:

1. times each route with `time_route`;
2. runs `repair`;
3. runs `insert.explain` on the dropped jobs.

When OR-Tools finds no solution, every job becomes `DOES_NOT_FIT`.

## 5. Timing (`timing.py`)

`time_route(problem, tech, job_ids, locked)` is the only code that computes times. `RouteTimer`:

1. Starts at `shift_start` at the start location.
2. For each job: drive with `problem.travel(tech, a, b, depart)`. With traffic, the factor at the real departure time applies.
3. Waits for the window start when early. Marks `WINDOW_MISSED` when late.
4. Places the break: during a wait when it fits, else before the job that would pass the break's latest start, else at the end.
5. Drives to the end location.
6. Totals `drive`, `metres`, `work`, and `overtime` on the `Route`.

## 6. Rules (`rules.py`)

`check_route(problem, route)` returns `Violation`s. Blocking: `SKILL_MISMATCH`, `VEHICLE_TYPE_MISMATCH`, `NOT_ALLOWED`, `WINDOW_VIOLATION`, `SHIFT_LIMIT`, `MAX_JOBS`. Warnings: `NOT_PREFERRED_TECH`, `OVERTIME`. `PLAIN` has the plain-English text of each blocking code.

## 7. Repair (`repair.py`)

The solver and the timing code can differ by a few minutes, for example about where a break falls, or because of rush-hour factors. `repair` times each route again and checks the rules. While a route has a blocking violation, it removes a job: the job named in the violation, else the last unlocked job. Removed jobs go through `insert.fill_gaps`. A job that fits nowhere becomes `DOES_NOT_FIT`.

`tests/test_solver.py::TestSolverMatchesTiming` runs the solver without repair on random days and asserts no rule breaks. A failure there means the model and the timing disagree.

## 8. Insertion and hints (`insert.py`)

`Inserter.best(job, tech_ids)` tries the job at every position of every allowed route, times each try, and keeps the clean try with the least extra driving.

| Use | Function |
|---|---|
| Fill gaps | `fill_gaps(problem, solution)` |
| Reasons and hints | `explain(problem, routes, dropped)`: a fit gives `NOT_WORTH_IT` with `hint_tech`, `hint_position`, `hint_extra`. No fit gives `DOES_NOT_FIT` with the blocking rules. |
| Drag preview | `edit.best_position` |

## 9. Save (`save.py`)

`save_solution(plan, collected, solution, road_source, action, only=None, summary="", snapshot=True)`:

1. Reads the published technicians and the progress already recorded on stops.
2. Deletes the routes to rewrite (`only` = technician ids, or all).
3. Makes a Technician Route per route with jobs. Each stop keeps the recorded progress of its job.
4. Sets `technician`, `route_plan`, `planned_start`, `planned_end`, and `status` on each placed job. A started job keeps its status. A job on a published route becomes Scheduled.
5. Sets dropped jobs of this plan back to Open.
6. Writes the plan totals, the Not planned table, and raises `revision`.
7. Saves a Route Plan Snapshot and moves `snapshot_cursor`.

## 10. Draw (`shapes.py`)

`draw_routes(plan_name, only=None)` asks `roads/route_shapes.LegShapes` for the shape of every leg and saves `leg_shape`, `leg_steps`, and `leg_km`. It returns False when any leg is an estimate.

## Weights in one place (`weights.py`)

| Constant or function | Value |
|---|---|
| `PRESETS` | Balanced (5,5,5,3,3), Least driving (10,4,5,1,2), Important jobs first (4,10,3,3,3), Fair workload (5,5,6,10,3) |
| `DROP_BASE` | 7,200 s: one priority step is worth two hours of driving |
| `PREFERRED_COST` | 600 s per weight unit |
| `DAY_DELAY` | 14,400 s per day of waiting, times the priority factor |
| `clamp` | Keeps each weight in 0..10 |
