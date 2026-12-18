# Permissions and install

## Roles

`install.create_roles` makes three roles. RouteWise Technician has no Desk access.

| Role | Desk |
|---|---|
| RouteWise Manager | Yes |
| RouteWise Dispatcher | Yes |
| RouteWise Technician | No |

DocType permissions are in each DocType JSON. See the table in [Roles and Permissions](../wiki/routewise-roles-and-permissions.md).

## Row-level rules (`permissions.py`)

Registered in `hooks.py` as `permission_query_conditions` and `has_permission`.

| DocType | Staff | Technician |
|---|---|---|
| Technician Route | All rows | `user` = the technician and `status` != Planned. Read only. |
| Service Job | All rows | Jobs on a stop of one of the technician's non-Planned routes. Read only. |

Staff means Administrator, System Manager, RouteWise Manager, or RouteWise Dispatcher.

`service_job_has_permission` returns True for everyone who is not a technician. A `has_permission` hook that returns None denies in Frappe 16, so the hook must return True explicitly.

Other helpers:

- `check_app_permission` shows RouteWise on the apps screen to staff and technicians.
- The map endpoints (`api.maps`) refuse users without a RouteWise role with "Only RouteWise users can use the map." Portal users cannot read the map config or report tiles.
- `require_manager` raises PermissionError unless the user is a System Manager or RouteWise Manager. Setup endpoints call it.

## Install, migrate and uninstall hooks

| Hook | Function | What it does |
|---|---|---|
| `after_install` | `install.after_install` | Runs `create_roles`, `ensure_settings`, `ensure_permissions` and `ensure_indexes` |
| `after_migrate` | `install.ensure_settings` | Saves RouteWise Settings once, so its defaults are stored, and sets the default company |
| `after_migrate` | `install.ensure_indexes` | Adds the indexes and the unique (`plan_date`, `depot`) key on Route Plan |
| `before_uninstall` | `install.before_uninstall` | Runs `remove_permissions` |

`ensure_permissions` runs at install only. It gives RouteWise Manager and RouteWise Dispatcher these rights on ERPNext doctypes (`install.ERPNEXT_ACCESS`):

| DocType | Rights |
|---|---|
| Address | read, write, create |
| Customer | read |
| Sales Order | read |
| Holiday List | read |
| Employee | read |

`after_migrate` does not call `ensure_permissions`. A right that an administrator removes stays removed after a migrate.

`remove_permissions` deletes the Custom DocPerm rows of the RouteWise roles on those doctypes. When the rest of the custom copy is equal to the standard DocPerm rules, it calls `reset_perms`, so the doctype follows the standard rules again. A custom copy that an administrator changed stays.

Uninstall does not delete the three roles. RouteWise keeps no permanent data in Redis. Its cache keys expire.

`ensure_indexes` adds these indexes (`install.INDEXES`):

| DocType | Indexes |
|---|---|
| Service Job | (`job_date`, `status`), (`route_plan`), (`status`), (`address`), (`source_doctype`, `source_name`) |
| Technician Route | (`route_plan`, `technician`), (`technician`, `plan_date`, `status`), (`user`) |
| Technician Route Stop | (`service_job`) |
| Route Plan Snapshot | (`route_plan`, `creation`) |
| Unavailability | (`technician`, `from_datetime`) |
| Route Plan | unique (`plan_date`, `depot`) |

`create_roles`, `ensure_settings` and `ensure_indexes` are safe to run again.

## Other hooks

| Hook | Value |
|---|---|
| `required_apps` | `erpnext`. Frappe is not listed: every site has it, and Pilot reads `frappe` in `[tool.bench.frappe-dependencies]` as the Frappe version, not as an app. |
| `fixtures` | Custom Field and Property Setter with `module = RouteWise` |
| `doc_events` | Address `validate` → `roads.pins.on_address_validate` |
| `website_route_rules` | `/routewise` and `/routewise/<path>` → `www/routewise`. `/track/<token>` → `www/track` |
| `page_renderer` | `pwa.ServiceWorkerRenderer` serves `/routewise/sw.js` |
| `add_to_apps_screen` | The RouteWise tile |
| `app_include_js` | `/assets/routewise/js/routewise_desk.js` |
| `scheduler_events` | See [Jobs, scheduler, realtime, cache](jobs-realtime-cache.md) |
| `doctype_js` | Form scripts for Address, Depot, Technician, Service Job, Sales Order, Route Plan, Technician Route |

## Service worker

`www/` cannot serve a `.js` file, so `pwa.ServiceWorkerRenderer` serves the built `public/frontend/sw.js` at `/routewise/sw.js`. It sets `Service-Worker-Allowed: /routewise/` and `Cache-Control: no-cache`. The worker's scope is then `/routewise/`, which covers `/routewise/tech`.

## Entry page

`www/routewise.py` redirects guests to the login, sets `X-Robots-Tag: noindex`, and puts a `boot` object in the page: site, user, roles, settings for the UI, map config, and the CSRF token. `www/routewise.html` is the built `index.html`, copied by the frontend build.

## Desk sidebar

The Desk sidebar is a module Sidebar record in `routewise/routewise/sidebar/`. It replaces the old `workspace_sidebar` fixture.
