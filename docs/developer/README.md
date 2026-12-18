# RouteWise: developer documentation

RouteWise is a Frappe app for ERPNext. It plans technician routes with Google OR-Tools on real road times, and it has a Vue single-page app for setup, dispatch, and technicians.

## Stack

| Layer | Technology |
|---|---|
| Framework | Frappe 16 and ERPNext 16 (`>=16.0.0,<17.0.0`). HRMS is optional. |
| Language | Python 3.14 |
| Optimizer | `ortools~=9.15` (routing solver). `planning/solver.py` also imports `numpy`, which `ortools` installs. `pyproject.toml` does not list it. |
| Road services | OpenRouteService, Valhalla, OSRM, Google Maps (Routes API), straight-line estimate |
| Traffic | Manual factors, HERE Matrix Routing, Google Routes |
| Frontend | Vue 3, Vue Router, Frappe UI, Tailwind CSS, Vite 5 |
| Map | MapLibre GL JS with OpenFreeMap styles, or Google 2D tiles |
| Timeline, lists | vis-timeline, SortableJS |
| Offline | A hand-written service worker, `idb-keyval` for the outbox |
| Browser tests | Playwright with axe |

## Repository layout

```
routewise/                       repository root
├── README.md
├── docs/                        this documentation
├── frontend/                    Vue SPA (Vite). Builds into routewise/public/frontend
│   ├── src/pages/               setup/, dispatch/, insights/, tech/, PinPage.vue
│   ├── src/components/          map, timeline, lists, dialogs
│   ├── src/stores/              plan.js (Dispatch), setup.js, techRoute.js
│   ├── src/lib/                 api, basemap, boot, colors, geo, mapImages, navigate,
│   │                            photo, polyline, socket, theme, time
│   ├── public/                  sw.js, manifest.json, icon.svg
│   └── e2e/                     Playwright specs
└── routewise/                   Python package
    ├── hooks.py
    ├── install.py               roles, settings, permissions, indexes, uninstall
    ├── permissions.py           technician row-level rules
    ├── pwa.py                   serves /routewise/sw.js
    ├── api/                     whitelisted endpoints
    ├── planning/                the planner (pure core + Frappe edges)
    ├── roads/                   road, geocode, traffic adapters and caches
    ├── setup/                   trade templates, place helpers
    ├── routewise/doctype/       DocTypes
    ├── routewise/print_format/  Technician Route Sheet
    ├── routewise/sidebar/       the Desk module sidebar (Sidebar record)
    ├── routewise/workspace/     the RouteWise workspace
    ├── fixtures/                Custom Fields on Address and Sales Order Item
    ├── public/js/               Desk form scripts
    ├── customers/               visit messages and the tracking page logic
    ├── proof.py                 photos and signatures
    ├── www/routewise.html|py    SPA entry page
    ├── www/track.html|py        public tracking page
    └── tests/                   unit and integration tests
```

## Reading order

1. [Architecture](architecture.md): the parts and how a plan run flows through them.
2. [Data model](data-model.md): the DocTypes.
3. [Planning engine](planning-engine.md): the OR-Tools model.
4. [Edits and undo](edits-and-undo.md): how a dispatcher change is applied.
5. [Compare plans and Plan week](compare-and-week.md): the two features built on the engine.
6. [Roads and maps](roads-and-maps.md): road times, caches, pins.
7. [API reference](api-reference.md).
8. [Jobs, scheduler, realtime, cache](jobs-realtime-cache.md).
9. [Permissions and install](permissions-and-install.md).
10. [Frontend](frontend.md).
11. [Testing](testing.md).
12. [Conventions](conventions.md).
13. [CI and release](ci-and-release.md).

## Common commands

```
bench --site <site> migrate
bench --site <site> clear-cache
bench build --app routewise                  # also runs the frontend build
cd apps/routewise/frontend && yarn dev       # Vite dev server, needs bench start
bench --site <test-site> run-tests --app routewise
bench --site <test-site> run-tests --module routewise.tests.test_solver
bench --site <site> export-fixtures --app routewise
```

Never run the tests on a site with real data. They create and change records.

The user documentation is in [../wiki](../wiki/routewise-overview.md). The index of all pages is [../README.md](../README.md).
