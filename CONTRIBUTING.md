# Contributing to RouteWise

Thank you for your help. This page tells you how to set up a test site, run the checks and send a change.

## Set Up a Test Site

1. Make a Frappe bench on the `version-16` branch, with MariaDB.
2. Get ERPNext `version-16` and RouteWise:

   ```
   bench get-app erpnext --branch version-16
   bench get-app https://github.com/karantarale-tech/routewise --branch develop
   bench new-site routewise.localhost --install-app erpnext --install-app routewise
   bench --site routewise.localhost set-config allow_tests true
   ```

3. Start the bench with `bench start`. Open `/routewise/setup` and complete the guided setup.

Use a site with test data only. Do not use a site with the data of a company.

## Run the Checks

1. Run the Python tests:

   ```
   bench --site routewise.localhost run-tests --app routewise
   ```

2. Install the pre-commit hooks once, then let them run on each commit:

   ```
   pip install pre-commit
   pre-commit install
   ```

   The hooks run Ruff, Prettier and ESLint. CI also runs Frappe's Semgrep rules.

3. Build the frontend after a change in `frontend/`: `cd frontend && yarn build`.

[Testing](docs/testing.md) tells you more, also about the browser tests. [CI and Release](docs/developer/ci-and-release.md) tells you what CI checks.

## Send a Change

1. Make a branch from `develop`.
2. Make one commit for each change. Add a test for each fix.
3. Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/). The release reads them:

   | Type | Use for | Release |
   | --- | --- | --- |
   | `feat:` | A new feature | Minor version |
   | `fix:` | A bug fix | Patch version |
   | `perf:` | A faster way, same result | Patch version |
   | `docs:`, `test:`, `ci:`, `chore:`, `refactor:` | No change for users | No release |

   Add `!` after the type, or a `BREAKING CHANGE:` footer, for a change that breaks existing sites.

4. Update the page in `docs/wiki` when users see the change.
5. Open a pull request to `develop`. Fill in the template.

## Releases

Work goes to `develop`. A release pull request takes `develop` to `version-16`. When it is merged, the release workflow sets the version, writes the GitHub release and tags it.

A new release is also listed in Frappe's app registry. See [CI and Release](docs/developer/ci-and-release.md#registry-listing-marketplaceyml).

## Code of Conduct

Everybody who takes part follows the [Code of Conduct](CODE_OF_CONDUCT.md).
