# Testing

Test sites, logins, and browser test commands are in [../testing.md](../testing.md). This page explains the test layout.

## Rules

- Run tests on a test site with `allow_tests`. Never on a site with real data.
- No test calls a real road, geocoding, or traffic service. HTTP is mocked. `tests/fake_valhalla.py` stands in for Valhalla and OSRM.
- A test that changes RouteWise Settings uses the `SettingsGuard` mixin (`tests/helpers.py`). It saves every field, the traffic rows, and the passwords, and puts them back afterwards.
- Never let a test save a real API key.

## Unit tests (`frappe.tests.UnitTestCase`)

These test the pure planner. They need no database rows.

| Module | Covers |
|---|---|
| `test_solver.py` | Order, windows, skills, breaks, reasons, priority and weights, hints, Fill gaps, locks, trucks, repair, and `TestSolverMatchesTiming` |
| `test_alternatives.py` | Compare plans: rules hold, every style appears once, merging, parallel equals sequential, KPIs, priority property |
| `test_week.py` | Plan week: spill to the next day, urgent jobs stay, due date and job date, nobody working, one day equals the old result, preferred person, split |
| `test_roads.py` | Road adapters with recorded responses, matrix blocks, cache |
| `test_traffic.py` | Traffic profiles and timing with rush hours |

### Scenario helpers (`tests/helpers.py`)

```python
from routewise.tests.helpers import H, job, plan, planned_ids, reasons, tech

LINE = [(0, 0), (1, 0), (2, 0)]               # points on a plane: 1 unit = 60 s and 1 km
problem, solution = plan(LINE, [tech("A")], [job("J1", 1), job("J2", 2, window=(9 * H, 10 * H))])
```

- `matrices(points)` builds `car` and `truck` (1.3 × slower) matrices from the plane.
- `plan(...)` runs `filter_jobs` and `solve` with a 1 s limit by default.
- Check properties, not exact routes: rules kept, reason codes, the direction a slider moves the result. Every result must pass `rules.check_route`.

## Integration tests (`frappe.tests.IntegrationTestCase`)

| Module | Covers |
|---|---|
| `test_plan_flow.py` | `PlanFlowCase` fixtures, Plan day, stops and legs, one plan per day, pins, edits, undo and redo, Fill gaps, publish, delete |
| `test_compare.py` | Compare plans: summary, plan unchanged, apply, undo, stale and expired |
| `test_week_flow.py` | Plan week: plans per day, dates kept, spill, urgent first day, moved jobs stay, published day left alone, no job on two days |
| `test_board.py` | Day strip, Plan other days, board traffic |
| `test_auto_and_leave.py` | Automatic plan for tomorrow, HRMS leave |
| `test_technician_and_setup.py` | Technician app endpoints, permissions, setup |
| `test_sources.py` | Jobs from Sales Orders |
| `test_maps.py`, `test_google.py` | Map config, Google tiles and elements meters |
| `test_settings_auto.py` | Automatic settings |

`PlanFlowCase` makes one depot ("Test Depot"), two technicians (Test Ann with gas and roof, Test Bob with roof), and four jobs on 2031-03-03. A planning job commits, so `setUp` patches `frappe.db.commit` and rolls back after each test. `purge()` deletes every test record before and after the class.

## Running

```
bench --site <test-site> run-tests --app routewise
bench --site <test-site> run-tests --module routewise.tests.test_week
```

## Known failures

At the time of writing, two tests fail on `develop` and are not related to planning:

- `test_board.TestPlanOtherDays.test_a_list_is_required`: `run_days` parses a comma string as JSON and raises a decode error instead of the expected type error.
- `test_google.TestGoogleSettings.test_the_setup_state_has_the_google_values_without_the_key`: the setup state now also returns `tiles_used` and `tiles_limit`.

## Browser tests

Playwright specs are in `frontend/e2e/`: `smoke`, `screens`, `dispatch`, `tech`, `setup`. They share one demo plan, so `workers` is 1. See [../testing.md](../testing.md).
