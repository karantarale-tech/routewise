<img src="./routewise/public/images/logo.svg" alt="RouteWise logo" width="64" align="left"/>

# RouteWise

**Technician routes for ERPNext: assign each job, order each route on real roads, and send it to a phone app.** A Frappe app for ERPNext v16.

[![CI](https://github.com/karantarale-tech/routewise/actions/workflows/ci.yml/badge.svg?branch=version-16&event=push)](https://github.com/karantarale-tech/routewise/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/karantarale-tech/routewise)](https://github.com/karantarale-tech/routewise/releases)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](license.txt)

[User guide](docs/wiki/routewise-overview.md) · [Install](#install) · [Releases](https://github.com/karantarale-tech/routewise/releases) · [Report a problem](https://github.com/karantarale-tech/routewise/issues/new/choose)

---

## From job to finished route

1. Make **Service Jobs**, or let RouteWise make one for each item line of a submitted Sales Order. A job has an address, a duration and the skills it needs.
2. Open **Dispatch**, pick a day and a depot, and click **Plan day**. RouteWise gives each job to a technician who has the skills and the hours, and puts each route in order.
3. Check the plan on the map and the timeline. Drag a job to another technician, lock it, and undo or redo. Each change is checked against the rules. A job that does not fit goes to **Not planned**, with the reason.
4. Click **Publish**. Each technician gets the route in the phone app. Customers can get their arrival window by email or text message.
5. The technician follows the route: directions, **On my way**, **Arrived**, photos, a signature, and **Done**. The app works with no signal and sends the updates later. **Insights** compares the plan with what was done.

You can also plan 3 or 7 days in one run, and compare the planning styles side by side.

## Why inside ERPNext

Jobs, customers, addresses, Sales Orders and invoices stay in one system. There is no second customer list, no sync job and no fee for each driver. The planner runs on your own site, and RouteWise sends no data to its publisher.

| Area | What RouteWise gives you |
| --- | --- |
| Planning | Skills, working hours and breaks, overtime, priorities, depots, and a fair spread of work. The planner never breaks a hard rule. |
| Roads | OpenRouteService, Valhalla, OSRM or Google Maps, with typical rush-hour traffic from HERE or Google. Or no service at all: **Estimates only**. |
| Dispatch | One screen with a map, a list for each technician, a timeline and the jobs that were not planned. |
| Technicians | A phone app that installs from the browser, with an offline queue. |
| Customers | Visit updates by email or text message, and a public tracking page. |
| Safety | Roles for managers, dispatchers and technicians. The server checks each permission. Keys are stored as passwords. |

## Options

Each option is in **RouteWise Settings**, and it is off until you turn it on. The first setup page walks through them.

| Option | What it does |
| --- | --- |
| Road Engine | The default is **Estimates only**: no address or position leaves your site. Choose OpenRouteService, Valhalla, OSRM or Google Maps for road times and the lines on the map. |
| Traffic | The default is **Off**. **Manual**, **HERE typical traffic** or **Google typical traffic** slows the drives by the time of day. |
| Send visit updates to customers | An email when the visit is scheduled and when the technician is on the way, with a link to the tracking page. |
| Also send a text message | Sends each customer message as an SMS too. It needs a gateway in SMS Settings. |
| Plan tomorrow automatically | RouteWise plans the next day by itself after a time that you set. |
| Publish it too | Publishes the automatic plan after it succeeds. |
| Read leave from HRMS | Approved leave removes a technician from the day. It needs HRMS. |

## Limits

- **One day, one depot:** a plan covers one day at one depot. To plan several days, use **Plan the next 3 days together** or **Plan the next 7 days together**.
- **No night shifts:** a shift cannot go past midnight.
- **Equipment and stock:** RouteWise does not check them. It matches skills only.
- **Traffic:** RouteWise uses typical traffic for the time of day, not live traffic.
- **Outside services:** the address search and the map tiles come from public services by default. See the [Privacy Policy](docs/wiki/routewise-privacy-policy.md) for each service and the data it receives.

## Requirements

- Frappe Framework and ERPNext v16. HRMS is optional.
- Python 3.14. The app installs Google OR-Tools.
- The scheduler on, workers for the `long`, `short` and `default` queues, and the socket.io process.
- HTTPS, for the technician app to work offline and to install on a phone.

## Install

```bash
bench get-app https://github.com/karantarale-tech/routewise --branch version-16
bench --site your-site install-app routewise
bench build --app routewise
```

See [Install RouteWise](docs/wiki/routewise-install.md) for production, upgrade, backup and uninstall.

## First setup

1. Give your users a role: **RouteWise Manager**, **RouteWise Dispatcher** or **RouteWise Technician**.
2. Open `/routewise/setup` as a manager. The [guided setup](docs/wiki/routewise-guided-setup.md) has 11 steps: welcome, the road service, traffic, depots, the working day, skills and job types, technicians, extras, the planning style, jobs and a final check. Each outside service has a live test.
3. Open **Dispatch**, pick a day, and click **Plan day**. Check the plan and click **Publish**.
4. Technicians open `/routewise/tech` on their phone and install the app.

## Background jobs

| Job | When | What it does |
| --- | --- | --- |
| Find missing pins | Every 10 minutes | Looks up the position of the addresses of open jobs that have none, a few at a time |
| Plan tomorrow | Every 15 minutes | Plans the next day when **Plan tomorrow automatically** is on and the set time has passed. It also frees plans that a stopped worker left in Planning. |
| Refresh traffic | At 03:00 on the 1st of each month | Reads the typical traffic again from HERE or Google, when that option is on and a key is set |

## Troubleshooting

| Problem | Fix |
| --- | --- |
| A plan stays at the progress bar | No worker runs the `long` queue. Start the workers, and click **Cancel** on the plan. |
| **Live updates paused** on the Dispatch map | The socket.io process is down, or nginx does not send `/socket.io` to it. Reload the page after you fix it. |
| The technician app does not work offline | The site uses HTTP. Set up HTTPS. |
| Pins stay **Not set** | No address search service answers. RouteWise tries again every 10 minutes. Place the pin by hand on the map. |
| The plan shows **Estimated times** | The road service did not answer for some pairs. Click **...** then **Redraw roads** when it is back. |
| Customers get no email | The site has no default outgoing Email Account. Add one. |

[Troubleshooting](docs/wiki/routewise-troubleshooting.md) lists every message and its cause.

## User guide

- [Overview](docs/wiki/routewise-overview.md)
- **Get Started:** [Install RouteWise](docs/wiki/routewise-install.md) and [Guided Setup](docs/wiki/routewise-guided-setup.md)
- **Daily Use**
  - Dispatching: [Dispatcher Daily Workflow](docs/wiki/routewise-dispatcher-daily-workflow.md), [Dispatch](docs/wiki/routewise-dispatch.md), [Jobs](docs/wiki/routewise-jobs.md) and [Insights](docs/wiki/routewise-insights.md)
  - In the Field: [Technician App](docs/wiki/routewise-technician-app.md) and [Customer Updates](docs/wiki/routewise-customer-updates.md)
- **Administration**
  - Setup: [Settings](docs/wiki/routewise-settings.md), [Technicians](docs/wiki/routewise-technicians.md), [Roads and Maps](docs/wiki/routewise-roads-and-maps.md) and [Automation](docs/wiki/routewise-automation.md)
  - Access and Security: [Roles and Permissions](docs/wiki/routewise-roles-and-permissions.md) and [Security and Privacy](docs/wiki/routewise-security-and-privacy.md)
- **Reference:** [Planning Rules](docs/wiki/routewise-planning-rules.md), [Troubleshooting](docs/wiki/routewise-troubleshooting.md) and [Glossary](docs/wiki/routewise-glossary.md)
- **Legal:** [Terms of Service](docs/wiki/routewise-terms-of-service.md) and [Privacy Policy](docs/wiki/routewise-privacy-policy.md)

## Develop

```bash
cd apps/routewise
pre-commit install
bench --site your-site set-config allow_tests true
bench --site your-site run-tests --app routewise
```

The tests make their own records and need no API key. The developer guide is in [docs/developer](docs/developer/README.md), the test guide in [docs/testing.md](docs/testing.md), and the changes in [CHANGELOG.md](CHANGELOG.md). See [CONTRIBUTING.md](CONTRIBUTING.md). Report a security problem as [SECURITY.md](SECURITY.md) tells you.

## License

Copyright (C) 2026 Karan.

RouteWise is free software under the [GNU Affero General Public License v3.0](license.txt) (AGPL-3.0). If you change RouteWise and let people use it over a network, you must give those users the source code of your changed version.

Google, HERE, OpenRouteService and Frappe are trademarks of their owners. This project is not affiliated with or endorsed by them.
