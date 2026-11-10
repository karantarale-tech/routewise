# RouteWise documentation

RouteWise plans the daily routes of field technicians in ERPNext. It gives each job to a technician, puts each route in order with Google OR-Tools, and draws the routes on real roads.

The documentation has two parts.

## Functional documentation

For dispatchers, managers, and anyone who decides how RouteWise is used. It explains what RouteWise does and the business rules it follows.

Start at [functional/README.md](functional/README.md).

| Page | Subject |
|---|---|
| [Overview and terms](functional/README.md) | What RouteWise does, and the words it uses |
| [Roles and access](functional/roles-and-access.md) | Who can see and do what |
| [Setup](functional/setup.md) | The guided setup page, step by step |
| [Jobs](functional/jobs.md) | How jobs are made, pinned, and dated |
| [Planning rules](functional/planning-rules.md) | What the planner must keep, and what it tries to do |
| [Planning a day](functional/planning-a-day.md) | Plan day, Re-plan, Fill gaps, styles, automatic plan |
| [Compare plans](functional/compare-plans.md) | The same day in every planning style |
| [Plan several days](functional/plan-several-days.md) | 3 or 7 days in one run |
| [Dispatch and editing](functional/dispatch-and-editing.md) | The Dispatch screen, moves, locks, undo |
| [Publishing and the technician app](functional/publishing-and-technician-app.md) | Publish, email, phone app, offline |
| [Statuses](functional/statuses.md) | The life of a job, a plan, and a route |
| [Not planned reasons](functional/not-planned-reasons.md) | Every reason code, and what to do |
| [Roads, maps, and traffic](functional/roads-maps-traffic.md) | Road services, map tiles, rush hours |
| [Customer updates, proof, live position, insights](functional/customers-proof-insights.md) | Messages and tracking page, photos and signature, live dots, the Insights page |
| [Limits](functional/limits.md) | What RouteWise does not do |

## Developer documentation

For people who change or run the code. It explains how RouteWise is built.

Start at [developer/README.md](developer/README.md).

| Page | Subject |
|---|---|
| [Overview](developer/README.md) | Stack, repository layout, reading order |
| [Architecture](developer/architecture.md) | Components, the planning flow, design rules |
| [Data model](developer/data-model.md) | DocTypes, custom fields, indexes |
| [Planning engine](developer/planning-engine.md) | Collect, checks, the OR-Tools model, timing, repair |
| [Compare plans and Plan week](developer/compare-and-week.md) | Parallel solves and technician-day vehicles |
| [Edits and undo](developer/edits-and-undo.md) | The edit path, revisions, snapshots |
| [Roads and maps](developer/roads-and-maps.md) | Road adapters, matrix cache, pins, Google meters, traffic |
| [API reference](developer/api-reference.md) | Every whitelisted method |
| [Jobs, scheduler, realtime, cache](developer/jobs-realtime-cache.md) | Background jobs, events, cache keys |
| [Permissions and install](developer/permissions-and-install.md) | Roles, permission hooks, install and migrate hooks |
| [Frontend](developer/frontend.md) | The Vue SPA, stores, PWA, Desk scripts |
| [Testing](developer/testing.md) | Test layout and how to run the tests |
| [Conventions](developer/conventions.md) | Coding rules and things learned the hard way |

## Other guides

- [User guide](user-guide.md): click-by-click help for each screen.
- [Road services and map data](self-hosting.md): OpenRouteService, Valhalla, OSRM, Google Maps.
- [Testing](testing.md): test sites, logins, and browser tests.
