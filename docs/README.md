# RouteWise Documentation

The documentation has two parts:

- The user documentation is in [wiki/](wiki/routewise-overview.md). A Frappe Wiki space shows these pages with Git Sync. The file [wiki/.wiki.json](wiki/.wiki.json) sets their order and groups them in the sidebar, two levels deep. The files stay in one folder, so links to them do not change.
- The developer documentation is in [developer/](developer/README.md).

## User Documentation

### Get Started

| Page | Subject |
|---|---|
| [Overview](wiki/routewise-overview.md) | What RouteWise does, the roles, the daily flow, the requirements |
| [Install RouteWise](wiki/routewise-install.md) | Install, production setup, upgrade, backup, uninstall |
| [Guided Setup](wiki/routewise-guided-setup.md) | The 11 setup steps and the Ready checks |

### Daily Use

#### Dispatching

| Page | Subject |
|---|---|
| [Dispatcher Daily Workflow](wiki/routewise-dispatcher-daily-workflow.md) | The tasks of a dispatcher, from before the day to after the day |
| [Dispatch](wiki/routewise-dispatch.md) | The Dispatch screen: plan, change, compare, publish |
| [Jobs](wiki/routewise-jobs.md) | Service Jobs, Sales Orders, import, map pins |
| [Insights](wiki/routewise-insights.md) | Planned against done |

#### In the Field

| Page | Subject |
|---|---|
| [Technician App](wiki/routewise-technician-app.md) | The phone app for technicians |
| [Customer Updates](wiki/routewise-customer-updates.md) | Visit messages and the tracking page |

### Administration

#### Setup

| Page | Subject |
|---|---|
| [RouteWise Settings](wiki/routewise-settings.md) | Every setting, tab by tab |
| [Technicians](wiki/routewise-technicians.md) | Technicians, hours, vehicles, time off, logins |
| [Roads and Maps](wiki/routewise-roads-and-maps.md) | Road services, self-hosting, Google, map, address search, traffic |
| [Automation](wiki/routewise-automation.md) | Automatic plan and the scheduled jobs |

#### Access and Security

| Page | Subject |
|---|---|
| [Roles and Permissions](wiki/routewise-roles-and-permissions.md) | Roles and rights |
| [Security and Privacy](wiki/routewise-security-and-privacy.md) | Data sent to outside services, keys, public data |

### Reference

| Page | Subject |
|---|---|
| [Planning Rules](wiki/routewise-planning-rules.md) | Rules, styles, statuses, not-planned reasons |
| [Troubleshooting](wiki/routewise-troubleshooting.md) | Messages, causes and fixes |
| [Glossary](wiki/routewise-glossary.md) | The words that RouteWise uses |

## Developer Documentation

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
| [Permissions and install](developer/permissions-and-install.md) | Roles, permission hooks, install, migrate and uninstall hooks |
| [Frontend](developer/frontend.md) | The Vue SPA, stores, PWA, Desk scripts |
| [Testing (developer)](developer/testing.md) | Test layout and test modules |
| [Conventions](developer/conventions.md) | Coding rules and lessons learned |
| [CI and release](developer/ci-and-release.md) | GitHub workflows, linters, release |
| [Testing (sites and browser tests)](testing.md) | Test sites, logins and browser tests |

## Change Log

See [CHANGELOG.md](../CHANGELOG.md).
