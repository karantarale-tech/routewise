# Testing

Test sites, logins, and browser test commands are in [../testing.md](../testing.md). This page explains the test layout.

## Rules

- Run tests on a test site with `allow_tests`. Never on a site with real data.
- No test calls a real road, geocoding, or traffic service. HTTP is mocked. `tests/fake_valhalla.py` stands in for Valhalla and OSRM.
- A test that changes RouteWise Settings uses the `SettingsGuard` mixin (`tests/helpers.py`). It saves every field, the traffic rows, and the passwords, and puts them back afterwards.
- Never let a test save a real API key.

## Unit tests (`frappe.tests.UnitTestCase`)

These classes test pure code. They need no database rows. Some modules have unit classes and integration classes. The table lists the unit classes only.

| Module | Unit classes cover |
|---|---|
| `test_solver.py` | Order, windows, skills, breaks, reasons, priority and weights, hints, Fill gaps, locks, trucks, repair, and `TestSolverMatchesTiming` |
| `test_alternatives.py` | Compare plans: rules hold, every style appears once, merging, parallel equals sequential, KPIs, priority property |
| `test_week.py` | Plan week: spill to the next day, urgent jobs stay, due date and job date, nobody working, one day equals the old result, preferred person, split |
| `test_roads.py` | Road adapters with recorded responses, polylines, matrix blocks, ORS retries and messages, the daily limit, OSRM, the adapter factory |
| `test_traffic.py` | Traffic profiles, timing with rush hours, HERE, settings to profile, whole-day profiles |
| `test_google.py` | Google matrix, routes and typical traffic (`TestGoogleMatrix`, `TestGoogleRoutes`, `TestGoogleTraffic`) |
| `test_settings_auto.py` | `TestAutomaticValues`: the automatic time limit, and the estimate speed and detour learned from road answers |
| `test_customers_and_proof.py` | `TestArrivalWindow`, `TestTapTime` |
| `test_insights.py` | `TestSummarise`: the KPI sums |
| `test_audit_fixes.py` | `TestKeysStayWithTheirService` (Google key never sent to the engine URL), `TestTrackingLink`, `TestCustomerSms` |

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
| `test_plan_safety.py` | Jobs of other depots' plans, started and finished jobs, stuck Planning, failed runs, cancelled jobs, locks, publish and delete, the week lock |
| `test_compare.py` | Compare plans: summary, plan unchanged, apply, undo, stale and expired |
| `test_week_flow.py` | Plan week: plans per day, dates kept, spill, urgent first day, moved jobs stay, published day left alone, no job on two days |
| `test_board.py` | Day strip, Plan other days, board traffic |
| `test_auto_and_leave.py` | Automatic plan for tomorrow, HRMS leave |
| `test_technician_and_setup.py` | `TechnicianCase` fixtures, technician app endpoints, permissions of technicians and staff, publish and pins, setup access, edits keep progress, pin lookups |
| `test_tech_api.py` | `TestStopByJob`: a status, a delay or proof sent with `job` reaches the job's stop after a route edit. A job on another route or an unpublished route is not found. |
| `test_customers_and_proof.py` | Customer messages, the tracking page, proof of service, live position |
| `test_insights.py` | `TestInsightsApi`: the Insights endpoint |
| `test_audit_fixes.py` | `TestMapIsForRouteWiseUsers`, `TestStopsOnlyMoveForward`, `TestUninstall` |
| `test_sources.py` | Job values, jobs from Sales Orders |
| `test_maps.py` | Map config, the Google tile meter and its limit, the server key never sent to a browser, the same key refused for map and server |
| `test_google.py` | `TestGoogleSettings`: the setup state without the key |
| `test_settings_auto.py` | `TestSettingsValues`: the road status, learned estimates, clearing road times, the setup state, manual traffic rows |

`PlanFlowCase` makes one depot ("Test Depot"), two technicians (Test Ann with gas and roof, Test Bob with roof), and four jobs on 2031-03-03. A planning job commits, so `setUp` patches `frappe.db.commit` and rolls back after each test. `purge()` deletes every test record before and after the class.

## Running

```
bench --site <test-site> run-tests --app routewise
bench --site <test-site> run-tests --module routewise.tests.test_week
```

## Browser tests

Playwright specs are in `frontend/e2e/`: `smoke`, `screens`, `dispatch`, `tech`, `setup`, `pages`. They share one demo plan, so `workers` is 1. Only `pages` runs in CI. It opens every page and fails on a script error, which catches a library update that builds but breaks a page. See [../testing.md](../testing.md).
