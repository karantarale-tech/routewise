# Compare plans and Plan week

Both features reuse the planning engine without changing its rules.

## Compare plans

### Files

| File | Role | Frappe |
|---|---|---|
| `planning/alternatives.py` | Solve per style, merge equal results, KPIs | No |
| `planning/compare.py` | Background job, cache, apply | Yes |
| `planning/edit.py::apply_orders` | Applies a stored order as an edit | Yes |
| `api/plan.py::compare_plans`, `alternatives` | Start, read | Yes |
| `api/edit.py::apply_alternative` | Apply | Yes |
| `frontend/src/components/ComparePlans.vue` | The dialog | |

### Flow

1. `compare_plans(plan)` checks write permission and calls `compare.enqueue_compare`. Queue `long`, `job_id = rw_compare::{plan}`, `deduplicate=True`.
2. `compare_job` builds a `PlanState` (collect, matrices, checks) once and clears `initial_routes`.
3. `alternatives.compare(problem, plannable, early)` solves once per style in `weights.PRESETS`.
4. Each candidate is stored in the cache for one hour. The summary goes to the browser in a `routewise_alternatives` event.
5. `apply_alternative(plan, index, revision)` loads the candidate and calls `edit.apply_orders`.

### Parallel solves

```python
workers = min(len(styles), workers or os.cpu_count())
waves = ceil(len(styles) / workers)
limit = max(1, problem.time_limit // waves)
```

`_run_parallel` uses a `ProcessPoolExecutor` with the `fork` context. Fork gives each child the road matrices without a copy and without pickling Frappe state. The children never touch the database. On `OSError`, `BrokenProcessPool`, or `ValueError`, the solves run one after another with `time_limit // len(styles)` each.

Each solve gets `dataclasses.replace(problem, weights=preset, time_limit=limit, initial_routes={})`.

### Merge and KPIs

Two styles with the same `(tech_id, job_ids)` routes share one `Candidate` with both style names. `kpis(problem, solution)` returns `planned`, `not_planned`, `high_priority` (planned jobs with priority + due boost ≥ 3), `drive_min`, `overtime_min`, and `spread_min` (max − min of work + drive per route).

### Cache

| Key | Value |
|---|---|
| `rw:alt:{plan}:list` | `{revision, current: {planned, not_planned, drive_min, overtime_min}, candidates: [{index, styles, kpis}]}` |
| `rw:alt:{plan}:{index}` | `{revision, styles, order: {tech: [jobs]}, not_planned: [NotPlanned as dict]}` |

### Apply

`compare.apply_candidate` raises `EditError` when the candidate is gone ("expired") or its revision is not the given one. `edit.apply_orders` then:

1. opens the plan with a row lock (`_open`);
2. sets each technician's order from the candidate;
3. puts the candidate's not-planned reasons in `editor.removed`;
4. calls `Editor.commit(summary, force=False)`.

So applying is an edit: the rules are checked, only changed routes are rewritten, a snapshot is saved, and undo works.

## Plan week

### Files

| File | Role | Frappe |
|---|---|---|
| `planning/week.py` | Technician-day ids, splitting the result per day | No |
| `planning/collect_week.py` | Builds one `Problem` for several days | Yes |
| `planning/week_job.py` | Background job: collect, solve, save per day, draw | Yes |
| `api/plan.py::plan_week` | Start | Yes |

### Technician-days

The solver plans one vehicle per `Technician`. For a week, each technician on each working day becomes one `Technician`:

```python
replace(t, id=f"{t.id}#{day}", day=day, person=t.id)
```

- `id` is unique, so `Problem.tech`, `rules`, `timing`, `repair`, and `insert` work unchanged.
- `person` is the real technician. The preferred-technician cost and rule compare `job.preferred` with `tech.person`.
- `day` is the offset from the first day. Shift times stay seconds from that day's midnight. The time dimension is per vehicle, so no global clock is needed.

Each `Job` gets `days`, the tuple of offsets it may use. `checks.JobCheck` keeps only technician-days whose `day` is in `job.days`.

The cost of waiting is `weights.day_cost(job, day) = day × DAY_DELAY × priority_factor(job)`, added to every arc into the job node in `solver._cost_matrix`.

### Collect (`collect_week.py`)

`WeekCollector(depot, dates, settings).run()` returns a `WeekCollected`:

| Attribute | Content |
|---|---|
| `problem` | The week `Problem` |
| `points` | One location list for all days |
| `offsets` | Day offsets that have at least one working technician |
| `dates`, `plans` | `{offset: date}`, `{offset: plan name or None}` |
| `early`, `notes` | Per offset |

Steps:

1. For each date: the saved Route Plan, or an unsaved one with `before_insert()` run for the defaults. A **Published** plan is skipped, and its offset is fixed.
2. One `Collector` per day, all sharing `(loc_ids, points)` through the `shared` argument. `technicians()` reads that day's hours, holidays, and unavailability.
3. Jobs: `job_date` between the first and last date, in a plannable or started status. A job on a fixed day, or started on a day outside the run, is skipped.
4. `job.days`: open offsets from `max(job_date, first date)` to the due date (or the last date). When the due date is before the first open day, the first open day is still allowed.
5. A lock counts only when the job's `route_plan` is one of the run's plans and its technician works that day. Then `job.days` is that one day.
6. The locked order of each saved plan is lifted to technician-day ids with `week.lift_orders`.
7. Weights, time limit, and traffic come from the first day's plan.

### Solve and save (`week_job.py`)

```
collect_week ─▶ fetch_matrices ─▶ filter_jobs + solve ─▶ week.split ─▶ save_solution per day
             ─▶ _release_jobs ─▶ commit ─▶ draw_routes per day ─▶ commit
```

- `week.split(problem, solution, offsets)` returns `{offset: (Problem, Solution)}` with real technician ids. Each day's jobs are copies whose `allowed` and `locked_to` hold that day's real ids.
- A dropped job is listed on its first possible day. With more than one day, `DOES_NOT_FIT` becomes `DOES_NOT_FIT_HORIZON`. A hint stays only when it points to a route on that same day.
- `_plan_doc` makes the missing Route Plans.
- `save_solution(plan, got.day(offset, problem), solution, road_source, "Plan week")` saves each day.
- `_release_jobs` sets a dropped job back to Open when it still points to one of the run's plans.

### Day locks

`plan_week` locks its days before it collects:

1. `_claim_days` reads each saved plan of the period with a row lock. It skips Published plans and plans that another run is planning. It calls `jobs.claim` on the others, so they show Planning, and it keeps their revision.
2. While the days are Planning, edits and Publish are refused on them.
3. `_plan_doc` saves a day only when the plan is still Planning by this run (`planning_job`) and its revision did not change. A day that someone cancelled, planned again, published or edited during the run is skipped.
4. `_release_days` gives each claimed day that was not saved back its old status. A failed run gives all its days back.

A job with no depot that is on another depot's plan is not taken. Started and finished jobs are never reopened.

### Moved jobs stay put

`Collector._jobs` includes jobs whose `route_plan` is the plan, and `_belongs_here` skips a plannable job whose `route_plan` is on another date. So a single-day Plan day or Re-plan neither drops nor steals a job that Plan week moved.

### Events

`week_job` sends `routewise_week` to the user who started it: `{depot, start, phase, pct}` during the run, then `{status: "Planned", plans}` or `{status: "Failed", error}`.

### Limits

- `MAX_DAYS = 7`. The API clamps `days` to 2..7.
- No cancel.
- The first day's traffic profile applies to every day.
- The time limit is the normal automatic limit, so it caps at 120 s.
