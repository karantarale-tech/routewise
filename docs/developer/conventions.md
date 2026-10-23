# Conventions

## Code

- Every new Python and JS file starts with the copyright header:

  ```
  # Copyright (c) 2026, Karan and contributors
  # For license information, please see license.txt
  ```

  Vue and CSS files have none.
- Keep functions small and files under about 300 lines. Put public functions at the top and helpers at the bottom.
- Comments are short and say why, not what.
- The planner core imports no `frappe`. See [Architecture](architecture.md).
- Ruff formats and lints the Python. Run `ruff check` and `ruff format` before a commit.

## Server

- Prefer a whitelisted method on the DocType controller for a document action. Use `routewise/api/` for cross-document calls.
- Every whitelisted function declares `methods=[...]` and type hints, and checks permission.
- Check that every id from the client is a `str`. A dict in a filter acts as a filter.
- Use `frappe.db.get_list` in user-facing code and `get_all` in background jobs. Use `ignore_permissions` only in background jobs.
- Use `frappe.qb` for joins and aggregates. No raw SQL. In Frappe 16, aggregates in `get_all` use dict syntax: `{"COUNT": "name", "as": "jobs"}`.
- Long work uses `frappe.enqueue(..., queue="long", job_id=..., deduplicate=True, enqueue_after_commit=True)`. Do not add a queue.
- Use `frappe.publish_realtime(..., after_commit=True)`. Event names start with `routewise_`.
- Cache keys start with `rw:` and have a TTL.
- Error messages tell the dispatcher what to do, in plain words.

## Data

- Change a standard DocType only with a Custom Field or Property Setter that has `module = RouteWise`, shipped as a fixture. Never make them in code at runtime.
- Custom Fields use the `rw_` prefix.
- DocType JSON comes from a generator script or is written by hand. A column break has an empty label. A section does not repeat the label of its table. Use Tab Breaks on long forms. Hide technical fields or make them read-only.
- Hide the fields of a feature that is not built (stock, equipment). Do not show a control that does nothing.
- Run `bench --site <site> migrate` after a DocType or fixture change.

## Frontend

- Use the `--rw-*` color variables. See [Frontend](frontend.md).
- A new setup step needs an entry in `stores/setup.js` (`STEPS` and `status`), a component in `SetupLayout.vue`, and a one-line summary.
- Never show a base map without its attribution.

## Things learned the hard way

- **`bench execute` hides errors.** When the function raises, bench falls back to `eval` and shows a `NameError`. Use `bench --site <site> console`.
- **Restart after Python or hook changes.** `bench restart`, then `bench --site <site> clear-cache`.
- **A Single DocType has no defaults until saved.** `install.ensure_settings` saves it.
- **A `has_permission` hook returning None denies.** Return True explicitly.
- **The Jinja sandbox blocks `__str__`.** Use `frappe.utils.format_time` in print formats.
- **Browser tests go through nginx.** Port 8000 does not serve `/assets`.
- **Service workers need HTTPS or localhost.**
- **OR-Tools break intervals need the service time per routing index**, not per node. With more than one vehicle, indexes and nodes differ.
- **Solver and timing must agree.** `TestSolverMatchesTiming` runs without repair, so a disagreement fails a test.
- **OpenRouteService daily limit.** `DailyLimitError` stops retries at once. The plan keeps its order and draws estimates. Use Redraw roads the next day.
- **Do not run tests that save Settings while someone uses the same site.** Their restore step can overwrite live changes.
- **Python 3.14 syntax.** Ruff formats `except (A, B):` as `except A, B:` (PEP 758). Both are valid on 3.14.

## Git

- Conventional prefixes: `feat:`, `fix:`, `test:`, `docs:`, `refactor:`.
- Commit messages and docs use Simplified Technical English.
- `PLAN.md` and `CLAUDE.md` are local files listed in `.gitignore`. Do not commit them.
