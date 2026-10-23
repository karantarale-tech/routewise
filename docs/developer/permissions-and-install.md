# Permissions and install

## Roles

`install.create_roles` makes three roles. RouteWise Technician has no Desk access.

| Role | Desk |
|---|---|
| RouteWise Manager | Yes |
| RouteWise Dispatcher | Yes |
| RouteWise Technician | No |

DocType permissions are in each DocType JSON. See the table in [Roles and access](../functional/roles-and-access.md).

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
- `require_manager` raises PermissionError unless the user is a System Manager or RouteWise Manager. Setup endpoints call it.

## Install and migrate hooks

| Hook | Function | What it does |
|---|---|---|
| `after_install` | `install.after_install` | `create_roles`, `ensure_settings`, `ensure_permissions` |
| `after_migrate` | `install.ensure_settings` | Saves RouteWise Settings once, so its defaults are stored, and sets the default company |
| `after_migrate` | `install.ensure_permissions` | Gives Managers and Dispatchers access to Address (read, write, create) and to Customer, Sales Order, Holiday List, Employee, Warehouse, Item (read) |
| `after_migrate` | `install.ensure_indexes` | Adds the indexes and the unique (`plan_date`, `depot`) key on Route Plan |

Every function is safe to run again.

## Other hooks

| Hook | Value |
|---|---|
| `required_apps` | `frappe`, `erpnext` |
| `fixtures` | Custom Field and Property Setter with `module = RouteWise` |
| `doc_events` | Address `validate` → `roads.pins.on_address_validate` |
| `website_route_rules` | `/routewise` and `/routewise/<path>` → `www/routewise` |
| `page_renderer` | `pwa.ServiceWorkerRenderer` serves `/routewise/sw.js` |
| `add_to_apps_screen` | The RouteWise tile |
| `app_include_js` | `/assets/routewise/js/routewise_desk.js` |
| `doctype_js` | Form scripts for Address, Depot, Technician, Service Job, Sales Order, Route Plan, Technician Route |

## Service worker

`www/` cannot serve a `.js` file, so `pwa.ServiceWorkerRenderer` serves the built `public/frontend/sw.js` at `/routewise/sw.js`. It sets `Service-Worker-Allowed: /routewise/` and `Cache-Control: no-cache`. The worker's scope is then `/routewise/`, which covers `/routewise/tech`.

## Entry page

`www/routewise.py` redirects guests to the login, sets `X-Robots-Tag: noindex`, and puts a `boot` object in the page: site, user, roles, settings for the UI, map config, and the CSRF token. `www/routewise.html` is the built `index.html`, copied by the frontend build.
