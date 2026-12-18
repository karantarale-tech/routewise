# CI and release

Two GitHub workflows in `.github/workflows/` check each change.

## Tests (`ci.yml`)

Runs on a push to `develop` or `version-16`, and on each pull request. A new run on the same pull request cancels the old one.

| Item | Value |
|---|---|
| Runner | `ubuntu-latest` |
| Services | MariaDB 11.8, two Redis containers (cache on port 13000, queue on port 11000) |
| Python | 3.14 |
| Node | 24 |

Steps:

1. Checks out the code and sets up Python, Node, and the pip and yarn caches.
2. Installs the MariaDB client.
3. Installs `frappe-bench` and runs `bench init --frappe-branch version-16`.
4. Runs `bench get-app erpnext --branch version-16` and `bench get-app routewise` from the checkout.
5. Runs `bench setup requirements --dev`.
6. Makes `test_site` and installs `erpnext` and `routewise` on it.
7. Runs `bench build`.
8. Sets `allow_tests` and runs `bench --site test_site run-tests --app routewise`.

The tests use no real road, search or traffic service. See [Testing](testing.md).

## Linters (`linter.yml`)

Runs on each pull request, and by hand (`workflow_dispatch`).

| Job | What it does |
|---|---|
| Frappe Linter | Runs `pre-commit` with the hooks of `.pre-commit-config.yaml`. Then runs Semgrep with the rules of `frappe/semgrep-rules` and `r/python.lang.correctness`. |
| Vulnerable Dependency Check | Runs `pip-audit --desc on .` on the Python dependencies |

The `pre-commit` hooks:

| Hook | Checks |
|---|---|
| `pre-commit-hooks` | Trailing spaces, merge conflict marks, Python syntax, JSON, TOML and YAML files, debug statements |
| `ruff` | Python lint, and import order (`--select=I --fix`) |
| `ruff-format` | Python format |
| `prettier` | JavaScript, Vue and SCSS files |
| `eslint` | JavaScript files |

Run the hooks on your computer before you push:

```
pre-commit install
pre-commit run --all-files
```

## Branches and versions

- `develop` is the branch for new work.
- `version-16` is the release branch for Frappe 16 and ERPNext 16.
- The version is in `routewise/__init__.py` (`__version__`). `pyproject.toml` reads it.
- Record each user-visible change in [CHANGELOG.md](../../CHANGELOG.md), under "Unreleased", until the release.
- Update the page in `docs/wiki/` in the same pull request as the change. A new page also needs a line in `docs/wiki/.wiki.json`.
