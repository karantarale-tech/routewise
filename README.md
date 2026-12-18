# RouteWise

RouteWise plans the daily routes of field technicians in ERPNext. It gives each job to a technician with the right skills, puts each route in order, and times it on real roads. A dispatcher checks and changes the plan on a map, then publishes it. Technicians follow their route in a phone app, and customers can get their arrival window.

## Main Features

- **Dispatch screen**: a map, a list for each technician, a timeline, and the jobs that were not planned, each with a reason.
- **Plan a day or several days**: one day at one depot, or 3 or 7 days in one run. Compare the planning styles side by side.
- **Edits with rule checks**: drag and drop jobs, lock them, and undo or redo each change.
- **Real road times**: OpenRouteService, Valhalla, OSRM or Google Maps, with typical rush-hour traffic.
- **Technician app**: the route, the next stop, directions, status buttons, photos, a signature and an offline queue.
- **Customer updates**: email or text messages with the arrival window, and a public tracking page.
- **Jobs from Sales Orders**: one job for each item line of a submitted Sales Order.
- **Guided setup and Insights**: an 11-step setup page with live tests, and planned against done figures.

## Requirements

- Frappe 16 and ERPNext 16 (`frappe>=16,<17`). HRMS is optional.
- Python 3.14. The app installs Google OR-Tools.
- The scheduler on, workers for the `long`, `short` and `default` queues, and the socket.io process.
- HTTPS, for the technician app to work offline and to install on a phone.

## Install

```
bench get-app https://github.com/karantarale-tech/routewise --branch version-16
bench --site <site> install-app routewise
bench build --app routewise
```

See [Install RouteWise](docs/wiki/routewise-install.md) for production, upgrade, backup and uninstall.

## First Use

1. Open `/routewise/setup` as a RouteWise Manager and complete the 11 steps.
2. Open **Dispatch**, pick a day, and click **Plan day**.
3. Check the plan and click **Publish**.
4. Technicians open `/routewise/tech` on their phone.

## Documentation

- User documentation: [docs/wiki](docs/wiki/routewise-overview.md). Start with the [Overview](docs/wiki/routewise-overview.md) and the [Guided Setup](docs/wiki/routewise-guided-setup.md).
- Developer documentation: [docs/developer](docs/developer/README.md).
- Testing, including the browser tests with three logins (manager, dispatcher, technician) and `RW_E2E_RESOLVE`: [docs/testing.md](docs/testing.md).
- All pages: [docs/README.md](docs/README.md).
- Changes: [CHANGELOG.md](CHANGELOG.md).
- [Terms of Service](docs/wiki/routewise-terms-of-service.md) and [Privacy Policy](docs/wiki/routewise-privacy-policy.md). RouteWise runs on your own site and sends no data to the publisher.

## Support and Contributing

- Questions and bugs: [GitHub issues](https://github.com/karantarale-tech/routewise/issues).
- Security problems: report privately, as [SECURITY.md](SECURITY.md) tells you.
- Changes to the code: see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Copyright (C) 2026 Karan.

RouteWise is free software under the GNU Affero General Public License, version 3 (AGPL-3.0). See [license.txt](license.txt).

If you change RouteWise and let people use it over a network, you must give those users the source code of your changed version.

This project is not affiliated with or endorsed by Frappe Technologies, Google, HERE or OpenRouteService.
