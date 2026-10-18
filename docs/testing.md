# Testing RouteWise

Run the tests on a test site, not on a site with real data. The test site needs `allow_tests`:

```
bench --site <test-site> set-config allow_tests true
```

## Python tests

```
bench --site <test-site> run-tests --app routewise
```

- Unit tests (`test_solver`, `test_roads`) need no database.
- Integration tests create their own records and roll them back. Planning jobs commit, so the tests patch `frappe.db.commit`.
- No test calls a real road service. HTTP is mocked, and `routewise/tests/fake_valhalla.py` stands in for Valhalla and OSRM.

## Browser tests

The browser tests need a site with planned days and three logins. The sample data tool can create them. The logins are:

| Login | Role |
|---|---|
| `rw.manager@test16.local` | RouteWise Manager |
| `rw.dispatcher@test16.local` | RouteWise Dispatcher |
| `rw.tech1@test16.local` (also `rw.tech2`, `rw.tech3`) | RouteWise Technician, linked to a technician with a published route |

All three use the password `Rw-test16-Pass!1`. Create the manager and dispatcher in Desk before the first run. Change the logins and the password with `RW_E2E_MANAGER`, `RW_E2E_DISPATCHER`, `RW_E2E_TECH` and `RW_E2E_PASSWORD`.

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

## Sample data for a test site

The app has no demo code. A developer tool outside the repository can fill a test site with sample data:
a small set, or a large US set (3 depots, 20 technicians, 15 working days, planned and partly published).
It lives in `dev/routewise-demo` next to the bench, with its own README. Run it on a test site only.
