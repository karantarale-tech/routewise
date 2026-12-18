# Testing RouteWise

Run the tests on a test site, not on a site with real data. The tests make and change records. The test site needs `allow_tests`:

```
bench --site <test-site> set-config allow_tests true
```

The test layout and the list of test modules are in [developer/testing.md](developer/testing.md).

## Python tests

```
bench --site <test-site> run-tests --app routewise
bench --site <test-site> run-tests --module routewise.tests.test_plan_safety
```

- Unit test classes (`UnitTestCase`) need no database rows. Examples: `test_solver`, `test_roads`, `test_week`, `test_alternatives`, `test_traffic`.
- Integration test classes (`IntegrationTestCase`) make their own records and roll them back. A planning job commits, so the tests patch `frappe.db.commit`.
- No test calls a real road, address search or traffic service. The tests mock HTTP. `routewise/tests/fake_valhalla.py` stands in for Valhalla and OSRM.

## Browser tests

The browser tests use Playwright. They need a site with planned days and three logins:

| Login | Role | Variable |
|---|---|---|
| Manager | RouteWise Manager | `RW_E2E_MANAGER` |
| Dispatcher | RouteWise Dispatcher | `RW_E2E_DISPATCHER` |
| Technician | RouteWise Technician, linked to a technician with a published route | `RW_E2E_TECH` |

All three logins use one password. Set it in `RW_E2E_PASSWORD`: it has no default. The default logins are `rw.manager@example.com`, `rw.dispatcher@example.com` and `rw.tech1@example.com`. Make the logins in Desk before the first run.

| Variable | What it sets |
|---|---|
| `RW_E2E_URL` | The site address. The default is `http://localhost:8000`. |
| `RW_E2E_RESOLVE` | Optional. `host=ip` for a site name that resolves only on this computer, for example `mysite.local=127.0.0.1`. |

```
cd apps/routewise/frontend
RW_E2E_URL=http://<site> RW_E2E_RESOLVE=<site>=127.0.0.1 yarn test:e2e
```

Use the address that nginx serves (port 80). The web server on port 8000 does not serve `/assets`.

| Spec | What it checks |
|---|---|
| `smoke.spec.js` | Every Desk form and list opens without errors. No section repeats its table label. No column break prints a heading. The Address pin fields are in place. |
| `screens.spec.js` | Dispatch and setup in light and dark at four widths: no sideways scroll, no translucent panels, no console errors. Accessibility checks with axe. |
| `dispatch.spec.js` | Dispatch with real data: open a stop, drag a stop to another technician, undo, and the skill rule. |
| `tech.spec.js` | The technician app, including the offline queue. |
| `setup.spec.js` | The setup page, the service worker, and the depot map. |
| `pages.spec.js` | Dispatch, Insights and each setup step open without a script error, and the setup map is drawn. It needs only one login that can see RouteWise and makes no records. CI runs it on every pull request, as `Administrator` on an empty site. Set `RW_E2E_USER` and `RW_E2E_PASSWORD` to run it elsewhere. |

The specs share one plan, so Playwright runs one worker.

## Sample Data for a Test Site

The app has no demo code. A developer tool outside the repository fills a test site with sample data. It has a small set and a large set (3 depots, 20 technicians, 15 working days, planned and partly published). Run it on a test site only.
