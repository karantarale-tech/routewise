# RouteWise

RouteWise plans the daily routes of field technicians in ERPNext.

It gives each job to the right technician, puts each route in order, and draws the route on real roads. A dispatcher can change the plan by drag and drop. Technicians see their route on their phone.

## What you get

- **Dispatch screen.** A map, a list per technician, a timeline, and a list of jobs that could not be planned, each with a reason.
- **Real roads.** Travel times and route lines come from a road service (OpenRouteService, Valhalla, OSRM or Google Maps). The map uses free OpenFreeMap tiles.
- **Easy edits.** Drag a job onto a technician, a route, or the timeline. RouteWise checks the rules, shows the new times, and locks the job. Undo and redo work for every change.
- **Technician app.** A phone page with the route, the next stop, directions, status buttons, photos, a signature box, and an offline queue.
- **Customer updates.** An email or text message when the visit is scheduled and when the technician is on the way, with a link to a tracking page.
- **Live position.** The Dispatch map shows where each technician is while the app is open.
- **Insights.** Jobs done, on-time arrivals and driving per job, for each day and each technician.
- **Jobs from Sales Orders.** One click on a submitted Sales Order makes one job for each item line, dated by its delivery date.
- **Guided setup.** A step-by-step page with live tests. It needs about 15 minutes.

## Install

You need Frappe and ERPNext version 16. HRMS is not required.

1. Get the app:

   ```
   bench get-app <repository-url> --branch version-16
   ```

2. Install it on your site:

   ```
   bench --site <site> install-app routewise
   ```

3. Open `/routewise` in your browser and follow the setup page.

`bench build` builds the frontend. The OR-Tools solver installs with the app.

## First use

1. Open the guided setup. Enter your own depot, technicians, and jobs. The setup page shows what is already saved and what needs attention.
2. Open **Dispatch**, pick a day, and click **Plan day**.
3. Move jobs if needed. Click **Publish** when the plan is ready.
4. Technicians open `/routewise/tech` on their phone.

See [the user guide](docs/user-guide.md) for the details. To run your own road service, see [self-hosting](docs/self-hosting.md).

All documentation is indexed in [docs/README.md](docs/README.md): a functional part for users ([docs/functional](docs/functional/README.md)) and a developer part ([docs/developer](docs/developer/README.md)).

## Requirements and limits

- A road service for real road times. Without one, RouteWise uses straight-line estimates and shows a banner.
- HTTPS for the technician app to work offline and to install on a phone. Browsers allow service workers on HTTPS only.
- A plan covers one day at one depot. Night shifts that cross midnight are not supported.
- RouteWise does not check equipment or stock.

## Develop

```
cd apps/routewise/frontend
yarn install
yarn dev                   # Vite dev server, needs bench start
yarn build                 # builds into routewise/public/frontend
```

Run the tests on a test site, not on a site with real data. See [the testing guide](docs/testing.md).

```
bench --site <test-site> run-tests --app routewise
cd frontend && RW_E2E_URL=http://<site> yarn test:e2e
```

The end-to-end tests need two users, a RouteWise Manager and a RouteWise Technician. See `frontend/playwright.config.js` for the settings.

## License

Copyright (C) 2026 Karan.

RouteWise is free software under the GNU Affero General Public License, version 3 (AGPL-3.0). See [license.txt](license.txt).

If you change RouteWise and let people use it over a network, you must give those users the source code of your changed version.
