# CI and release

Two GitHub workflows in `.github/workflows/` check each change.

## Tests (`ci.yml`)

Runs on each pull request, and on a push to `version-16`. A push to `develop` does not run it again, because the pull request that made the change already passed. A new run on the same pull request cancels the old one.

| Item | Value |
|---|---|
| Runner | `ubuntu-latest` |
| Services | MariaDB 11.8, two Redis containers (cache on port 13000, queue on port 11000) |
| Python | 3.14 |
| Node | 24 |

Three jobs run side by side, and each one makes its own bench and `test_site`:

| Job | What it runs |
|---|---|
| `Server (Tests 1 of 2)` | The first half of the test files, with `bench run-parallel-tests --total-builds 2 --build-number 1`. |
| `Server (Tests 2 of 2)` | The second half, with `--build-number 2`. |
| `Server (Install checks)` | `bench build`, the browser test `frontend/e2e/pages.spec.js`, two migrations, and an uninstall that must leave no custom fields or DocTypes. |

Frappe splits the test files by their number of tests. The job `Server` waits for the three jobs and passes only when all of them pass. The branch rules require this job, so its name must stay `Server`.

Each job:

1. Checks out the code and sets up Python, Node, and the pip and yarn caches.
2. Installs the MariaDB client.
3. Installs `frappe-bench` and runs `bench init --frappe-branch version-16`.
4. Runs `bench get-app erpnext --branch version-16` and `bench get-app routewise` from the checkout.
5. Runs `bench setup requirements --dev`.
6. Makes `test_site` and installs `erpnext` and `routewise` on it.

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

## Release Flow

1. Work is merged into `develop`, with Conventional Commit messages.
2. The **Release pull request** workflow (`release-pr.yml`) keeps one pull request open from `develop` to `version-16`. Its title counts the commit types.
3. A code owner merges that pull request.
4. The **Release** workflow (`release.yml`) runs semantic-release on `version-16`:
   - `fix:` and `perf:` give a patch version, `feat:` a minor version, and `!` or `BREAKING CHANGE:` a major version. Other types give no release.
   - It sets `__version__`, commits the bump with `[skip ci]`, tags `v<version>` and writes the GitHub release.
   - It merges `version-16` back into `develop`. When the merge has a conflict, it opens a pull request instead.
5. The first release is `v1.0.0`.

Both workflows use the token of a GitHub App, so their pushes and pull requests start CI, and the release can pass the branch rules. The repository needs:

| Name | Kind | Value |
| --- | --- | --- |
| `RELEASE_APP_CLIENT_ID` | Variable | The client ID of the release app |
| `RELEASE_APP_PRIVATE_KEY` | Secret | A private key of the release app |

Install the release app on the repository with **Contents** and **Pull requests** read and write.

One GitHub App can serve all of an owner's repositories. Each repository names its own bot, in `BOT_NAME` at the top of `release.yml`. The release commits, the tag and the merge-back commit show that name, for example `routewise-release[bot]`. Set `BOT_NAME` to `<app>-release` when you copy the workflows to another repository. A fork or another owner makes their own GitHub App and sets the same two values on their repository.

## Registry Listing (`marketplace.yml`)

Frappe's app registry is the `frappe/marketplace` repository. Pilot reads it for `get-app`. A release reaches it through a pull request on the registry. Pushing to `version-16` lists nothing.

1. The **Release** workflow calls `marketplace.yml` when it tags a new version.
2. `marketplace.yml` runs the registry's `tools/add_release.py` on the release commit. It pushes the branch `publish/routewise-version-16` to your fork of the registry, and opens or updates one pull request on `frappe/marketplace`.
3. The registry checks the commit (schema, Semgrep rules and an install test). A pull request that only adds a release merges on its own.

The workflow does nothing, and shows a warning, until the repository has:

| Name | Kind | Value |
| --- | --- | --- |
| `MARKETPLACE_FORK` | Variable | Your fork of `frappe/marketplace`, as `owner/name` |
| `MARKETPLACE_PR_TOKEN` | Secret | A classic personal access token of the fork's owner, with only the `public_repo` scope |

A fine-grained token cannot open a pull request on a repository of another owner. To list the newest commit of `version-16` again, run **Actions**, **Marketplace**, **Run workflow**.

The first listing of the app is a separate pull request on the registry that adds RouteWise to `apps.json`. After it merges, each release updates the entry.

