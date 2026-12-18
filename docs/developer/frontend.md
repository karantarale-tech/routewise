# Frontend

## The SPA

The app in `frontend/` is Vue 3 with Vue Router, Frappe UI, and Tailwind CSS, built by Vite.

- `yarn build` runs `vite build --base=/assets/routewise/frontend/` into `routewise/public/frontend`, then copies `index.html` to `routewise/www/routewise.html`.
- `bench build --app routewise` runs the same build.
- `yarn dev` starts the Vite dev server with hot reload. It needs `bench start`.

### Routes (`src/router.js`)

| Path | Page | Who |
|---|---|---|
| `/routewise/` | Redirect: technicians to `/tech`, a Manager before setup is complete to `/setup`, everyone else to `/dispatch` | Everyone |
| `/routewise/setup/:step?` | `pages/setup/SetupLayout.vue` and `steps/*` | Staff |
| `/routewise/dispatch` | `pages/dispatch/Dispatch.vue` | Staff |
| `/routewise/insights` | `pages/insights/Insights.vue` | Staff |
| `/routewise/pin` | `pages/PinPage.vue`, full-screen pin editor for Desk forms | Staff |
| `/routewise/tech` | `pages/tech/TechToday.vue` | Technicians |
| `/routewise/tech/stop/:seq` | `TechStop.vue`. A reload of this page works. | Technicians |
| `/routewise/tech/directions/:seq` | `TechDirections.vue` | Technicians |

### Stores

| Store | Screen | Holds |
|---|---|---|
| `stores/plan.js` | Dispatch | `state` (plan, routes, jobs, days, selection, progress, busy, weekRun), `compare`, and every action: run, cancel, publish, edits, undo, Compare plans, Plan week. Listens to the realtime events. |
| `stores/setup.js` | Setup | `STEPS`, the `status` computed with a one-line summary per step, load and save |
| `stores/techRoute.js` | Technician app | The route, an offline copy, the outbox and the failed list. An outbox entry is `{id, method, args}` for `update_stop_status`, `add_proof` or `running_late`. The args carry the `job`, so an entry still reaches its stop after a route edit. Every change to the outbox goes through `changeOutbox`, which runs one change at a time. Also reports the position, and signs out (`logout`). |

When the board cannot load, Dispatch shows "The board could not be loaded" with the error and a **Retry** button.

All edits in `plan.js` go through one `edit(method, args, summary)` function. It sends the current revision, reloads the board, and shows the drive-time change.

`state.busy` follows the plan status (Planning). Plan week spans several plans, so it uses its own `state.weekRun`. `Dispatch.vue` combines them in `working`.

### Components

| Component | Role |
|---|---|
| `DispatchToolbar.vue` | Day, depot, style, search, undo, plan buttons, the **...** menu |
| `DayStrip.vue` | The day strip: 14 days, 7 on a screen narrower than 1180 px |
| `KpiBar.vue` | Plan figures, or the progress bar |
| `TechnicianRail.vue`, `DragList.vue` | Technician lists with SortableJS drag and drop |
| `RouteMap.vue` | MapLibre map. Stops and routes are GeoJSON layers, not DOM markers. |
| `Timeline.vue` | vis-timeline rows per technician |
| `NotPlannedPanel.vue` | Not planned jobs grouped by reason |
| `JobCard.vue` | Job details and actions |
| `ComparePlans.vue` | The Compare plans dialog |
| `SignaturePad.vue` | The signature box of the technician app |
| `AddressSearch.vue`, `PreviewMap.vue`, `Field.vue`, `MoreMenu.vue`, `Icon.vue` | Shared parts |

### Library (`src/lib/`)

| File | Role |
|---|---|
| `api.js` | `call(method, args, {get})` with the CSRF token. Turns server errors into `ApiError`. |
| `socket.js` | The socket.io connection. `boot.dev_server` says if the page comes from the development server. Then the socket uses its own port (`socketio_port`, default 9000). Otherwise it uses the page origin, so a production site behind nginx works on any port. `socketState.connected` drives the **Live updates paused** pill on Dispatch. |
| `boot.js` | The `boot` object from the entry page |
| `basemap.js`, `mapImages.js` | Map style, Google tiles counting, marker images |
| `polyline.js`, `geo.js` | Polyline6 decode, point along a line |
| `time.js` | Time and duration formatting |
| `colors.js` | Technician colors, priority styles, reason labels (`REASONS`) |
| `theme.js` | Light and dark |
| `navigate.js` | Opens the phone's map app |
| `photo.js` | `shrink(file)`: makes a camera photo a JPEG of at most 1280 px before upload |

### Design rules

- Colors come from the `--rw-*` CSS variables in `src/index.css` (`bg-rw-surface`, `text-rw-ink`, …). They are opaque in light and dark. Do not use Frappe UI gray classes or fixed Tailwind colors.
- Technician colors are colorblind-safe on light and dark maps.
- Do not move the map while the user drags a pin.
- Read pins with `queryRenderedFeatures`, not from the source. The map element has `__map` for tests.
- Only add the libraries already in `package.json` without agreement.

## Offline technician app

- `frontend/public/sw.js` caches the app shell (`/routewise/tech`) and the built files. It never caches API answers. Each build gets new caches.
- `stores/techRoute.js` keeps the route copy, the outbox and the failed list in IndexedDB (`idb-keyval`). The keys include the user (`rw_route:<user>`, `rw_outbox:<user>`, `rw_failed:<user>`). A shared phone never shows or sends the work of another user. Old keys without a user move to the signed-in user's queue. The old route copy is dropped.
- The store sends the outbox in order when online, and every minute. The server treats a repeat as a no-op. The app sends the tap time in UTC, and `api.tech._site_time` converts it to the site's time zone.
- A lost session keeps the queue. The API client sends the user to the login page. After login, the queue is sent.
- Any other refusal moves the entry to the failed list. The technician sees it and can dismiss it.
- Queued changes show on top of the loaded route, so the screen never goes back.
- `logout()` removes the route copy and the offline caches. Unsent updates stay for the next sign-in.
- Service workers need HTTPS or localhost.

## Desk scripts (`routewise/public/js/`)

| File | Form | Adds |
|---|---|---|
| `routewise_desk.js` | Every Desk page | `window.routewise` helpers: `openPin(doctype, name)` (open the pin page), `openDispatch(params)` (open Dispatch), `pinButton(frm, doctype, name)` (add the pin button) |
| `address.js` | Address | **RouteWise > Set map pin**, **Find pin automatically**, and a warning when there is no pin |
| `depot.js`, `technician.js` | Depot, Technician | **Set map pin** |
| `service_job.js` | Service Job | **Set map pin**, **Show on map** (opens Dispatch), and a warning when the address has no pin |
| `route_plan.js` | Route Plan | **Open in Dispatch** |
| `technician_route.js` | Technician Route | **Show on map** |
| `sales_order.js` | Sales Order | **RouteWise > Create Service Jobs** |

The pin buttons open `/routewise/pin` in full screen. Desk forms have no embedded map.
