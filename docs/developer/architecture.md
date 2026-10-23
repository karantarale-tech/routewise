# Architecture

## Components

```
Browser                                  Frappe server                          Outside services
───────                                  ─────────────                          ────────────────
/routewise/setup  ─┐                     api/setup.py, api/health.py
/routewise/dispatch├─ Vue SPA ── call ─▶ api/board.py, api/plan.py, api/edit.py
/routewise/tech   ─┘   │                 api/tech.py, api/geo.py, api/maps.py
                       │                       │
                       │                       ▼
                       │                 planning/ (jobs, collect, solver, save)
                       │                       │                    ┌─▶ OpenRouteService
                       │                       ▼                    ├─▶ Valhalla / OSRM
                       │                 roads/ (matrix, shapes) ───┼─▶ Google Routes
                       │                       │                    ├─▶ HERE (traffic)
                       │                       ▼                    └─▶ Photon / Nominatim
                       │                 Redis cache (rw:*)
                       │
                       ├─ socket.io ◀─── frappe.publish_realtime (routewise_*)
                       └─ map tiles ───────────────────────────────────▶ OpenFreeMap / Google tiles
Desk forms ── public/js/*.js ── same APIs
```

The browser never calls a road, geocoding, or traffic service. It calls RouteWise APIs, which cache and rate-limit. Map tiles are the only direct browser calls.

## The planning flow

A plan run is a background job: `planning/jobs.py::plan_day`.

```
Route Plan ──collect──▶ Problem ──fetch_matrices──▶ Problem + road matrices
                                                        │
                           checks.filter_jobs ◀─────────┘
                              │ plannable jobs, early NotPlanned
                              ▼
                        solver.solve (OR-Tools)
                              │ job order per technician
                              ▼
                        timing.time_route ─▶ repair ─▶ insert.explain
                              │ Solution (routes + not planned with hints)
                              ▼
                        save.save_solution ─▶ commit ─▶ shapes.draw_routes ─▶ commit
                              │
                              ▼
                        realtime: routewise_progress …, routewise_done
```

1. **Collect** (`planning/collect.py`) reads the Route Plan, technicians, unavailability, HRMS leave, and jobs. It builds a `Problem` of plain dataclasses. Every place gets a location index.
2. **Fetch matrices** (`planning/session.py::fetch_matrices`) gets a seconds and metres matrix per vehicle profile through `roads/matrix.py`.
3. **Checks** (`planning/checks.py`) set `job.allowed` and drop jobs that can never be planned, with a reason.
4. **Solve** (`planning/solver.py`) builds and runs the OR-Tools model.
5. **Time** (`planning/timing.py`) turns each job order into stops with arrival, start, and finish times.
6. **Repair** (`planning/repair.py`) takes out any job that breaks a hard rule after timing and places it again if possible.
7. **Explain** (`planning/insert.py`) gives each dropped job a reason and a hint.
8. **Save** (`planning/save.py`) writes Technician Routes, job fields, plan totals, and an undo snapshot.
9. **Draw** (`planning/shapes.py`) fetches road shapes for each leg.

## Design rules

- **The solver core has no Frappe imports.** `model.py`, `solver.py`, `timing.py`, `rules.py`, `checks.py`, `insert.py`, `repair.py`, `weights.py`, `traffic.py`, `alternatives.py`, and `week.py` import no `frappe`. Tests run them without a database.
- **Only the edges touch the database.** `collect.py`, `collect_week.py`, `save.py`, `jobs.py`, `week_job.py`, `compare.py`, `edit.py`, and `session.py`.
- **One timing function.** `timing.time_route` is the only code that computes arrival and finish times. The solver output, edits, repair, hints, and tests all use it.
- **Roads everywhere.** Planning costs, ETAs, map lines, and directions come from the same road service and profile. A straight-line value is labeled "estimate".
- **One edit path.** Every dispatcher change goes through `planning/edit.py`: time again, check rules, save, lock, snapshot, draw the changed legs.
- **Units.** Inside the planner, times are integer seconds from local midnight, and distances are integer metres.
- **No extra infrastructure.** Every setting has a default. The app needs no `site_config` keys and no extra worker queues. Long work uses the `long` queue.

## Plan modes

| Mode | Entry | Solver input |
|---|---|---|
| `full` (Plan day) | `RoutePlan.plan_day("full")` | `initial_routes` cleared. Locks kept. |
| `replan` (Re-plan) | `RoutePlan.plan_day("replan")` | Warm start from the current routes. Locks kept. |
| `fill` (Fill gaps) | `RoutePlan.plan_day("fill")` | No solver. `insert.fill_gaps` inserts unplanned jobs by cheapest insertion. |
| Compare plans | `compare.compare_job` | One solve per preset, in parallel. Nothing saved until applied. |
| Plan week | `week_job.plan_week` | One solve over technician-days. One save per day. |
