# NxtWash Automation Framework

UI Automation Framework for:

- SuperAdmin Portal
- Admin Portal
- POS App
- Tunnel App
- Customer Portal

## Tech Stack

- Python (3.10+)
- Selenium
- Pytest
- Allure + pytest-html (reporting)

## Prerequisites

- Python 3.10 or newer
- Google Chrome installed (ChromeDriver is downloaded automatically by `webdriver-manager`)

## Setup

1. Create and activate a virtual environment:

   ```bash
   python3 -m venv venv
   source venv/bin/activate        # macOS / Linux
   # .\venv\Scripts\activate       # Windows (PowerShell)
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Configure credentials. Copy the example file and fill in real values:

   ```bash
   cp .env.example .env
   ```

   Edit `.env`:

   ```
   SUPERADMIN_USERNAME=your_superadmin_email
   SUPERADMIN_PASSWORD=your_superadmin_password
   ADMIN_PORTAL_USERNAME=your_admin_email
   ADMIN_PORTAL_PASSWORD=your_admin_password
   ```

   `.env` is git-ignored and never committed. Tests that only check the
   login/UI screens run without credentials; tests that log in require them.

## Configuration

- Environment URLs live in `config/staging.yaml` and `config/production.yaml`.
- Default environment is **staging**. Switch at runtime with `--env` or the
  `TEST_ENV` environment variable:

  ```bash
  pytest --env production
  TEST_ENV=production pytest
  ```

- Credentials are read from environment variables (loaded from `.env`).

## Running Tests

Run the full suite:

```bash
pytest
```

Run a specific portal, folder, file, or single test:

```bash
pytest tests/admin_portal/
pytest tests/admin_portal/login/
pytest tests/admin_portal/login/test_login_ui.py
pytest tests/admin_portal/login/test_login_ui.py::test_login_page_loads
```

### Markers

`admin` and `superadmin` are added automatically by location. `smoke` is added by
hand to a small set of core checks per module:

| Marker        | Selects                                  |
| ------------- | ---------------------------------------- |
| `admin`       | everything under `tests/admin_portal/`   |
| `superadmin`  | everything under `tests/superadmin/`     |
| `smoke`       | tests with `@pytest.mark.smoke`          |

Suites also tag tests by intent via decorators — `sanity`, `regression`, `validation`,
`export`, `permissions`, `e2e` — so you can target a depth of coverage:

```bash
pytest -m smoke
pytest -m "admin and sanity"
pytest -m regression
pytest -m superadmin
pytest tests/admin_portal/memberships   # target a feature by path
```

Marker hygiene is enforced (`--strict-markers`): unknown markers fail fast.
All markers are registered in `pytest.ini`.

### Browser behavior

| Flag               | Effect                                                        |
| ------------------ | ------------------------------------------------------------- |
| _(default)_        | Visible Chrome, closed after each test                        |
| `--headless`       | Run headless (no window) — recommended for CI / servers       |
| `--single-window`  | Reuse one browser window across a grouped screen suite        |

Headless can also be toggled with the `HEADLESS=1` environment variable.

```bash
pytest --headless
```

### Parallel execution

```bash
pytest -n 2 --headless
```

### Retries

Automatic reruns are not used. `pytest-rerunfailures` crashes `pytest-xdist` workers in
this suite (see the notes in `run-suite.yml`), so fix the cause of an intermittent failure.

## Reports

Every run automatically writes Allure results to `reports/allure-results/`
(configured in `pytest.ini`). You can additionally produce a self-contained
HTML report and JUnit XML:

```bash
pytest --headless \
       --html=report.html --self-contained-html \
       --junitxml=results.xml
```

- **Allure** (rich, with history/trends) — install the CLI separately
  (`brew install allure`) then:

  ```bash
  allure serve reports/allure-results
  ```

- **pytest-html** — `report.html` is a single shareable file (email / Slack).
- **JUnit XML** — `results.xml` for CI dashboards and test-management tools.

### Failure artifacts

On any failure the framework automatically captures and attaches:

- a **screenshot** → `reports/screenshots/`
- the **page source** (HTML) → `reports/logs/`
- the current **URL** and a log line → `reports/logs/test_run.log`

Screenshots and page source are also attached to the Allure report for each
failed test.

## Continuous Integration

All workflows are **manual only** (`workflow_dispatch`) — nothing runs
automatically on push or PR to any branch. Trigger them from the Actions tab or
with `gh workflow run <file> --ref <branch>`:

| Workflow | Runs |
|---|---|
| `suite-admin.yml` | Admin Portal full suite (one parallel job per module), or targeted: `-f test_path="<path> <path>"` runs each path as a parallel job; join paths with commas (no spaces) to run them in one job, which tests sharing a managed record need |
| `suite-admin-aws.yml` | Same as `suite-admin.yml`, on the EC2 runner |
| `suite-admin-smoke.yml` | Admin Portal smoke (`-m smoke`) |
| `run-wash-packages.yml` | Only the wash_packages module |
| `suite-superadmin-github.yml`, `suite-superadmin-aws.yml` | Superadmin full suite on GitHub-hosted / EC2 runners (optional `test_path` to run specific tests) |
| `suite-superadmin.yml` | Superadmin full suite, runner chosen at dispatch |
| `suite-superadmin-smoke.yml` | Superadmin smoke (choose `ubuntu-latest` or `self-hosted`) |
| `suite-prod-smoke.yml`, `suite-superadmin-prod-smoke.yml` | Read-only production smoke |

Every workflow calls the reusable `run-suite.yml`, which installs Chrome and
dependencies, runs tests **headless**, and uploads Allure results,
`report.html`, `results.xml`, screenshots, and logs as build artifacts.

Add credentials as repository secrets: `SUPERADMIN_USERNAME`,
`SUPERADMIN_PASSWORD`, `ADMIN_PORTAL_USERNAME`, `ADMIN_PORTAL_PASSWORD`.

## Project Structure

```
config/        Environment URLs (staging/production) and user mapping
core/          Driver factory and config manager
fixtures/      Pytest fixtures (browser)
pages/         Page Objects (Page Object Model)
  common/      BasePage shared helpers
  admin_portal/
  superadmin/
tests/         Test suites, grouped by portal and feature
conftest.py    Root pytest config (options, markers, failure capture)
pytest.ini     Pytest settings, markers, report defaults
.github/       CI workflow
```

## Test Data Management (managed resources)

Admin Portal catalog entities (memberships, discounts, sites, ...) **cannot be
deleted** through the product, so tests can't create-and-delete throwaway data.
Instead each feature keeps **one dedicated record** and **resets it to a known
baseline before and after** every test that mutates it — no delete needed, no
data accumulation, and parallel-safe as long as each test owns its own record.

- Shared engine: `tests/admin_portal/_managed.py` (`managed_name`,
  `managed_resource`). Records are named with the `AUTOTEST` prefix so they are
  easy to identify and sweep.
- Reference implementation: **Memberships** — see `reset_managed_membership` and
  the `managed_membership` fixture in
  `tests/admin_portal/memberships/conftest.py`, exercised by
  `test_memberships_managed.py`.

### Adding managed data to a new feature (the repeatable part)

1. In the feature's `conftest.py`:
   ```python
   from tests.admin_portal._managed import managed_name, managed_resource

   MANAGED_X = managed_name("Widget")          # -> "AUTOTEST Widget"

   def reset_managed_x(browser):
       page = open_x_page(browser)
       if not page.x_exists(MANAGED_X):
           page.create_x(MANAGED_X, ...)        # create once
       # reset the fields tests mutate back to baseline
       ...
       return page

   managed_widget = managed_resource(reset_managed_x)   # the fixture
   ```
2. Have mutating tests request the `managed_widget` fixture instead of
   `create_*_if_missing`. Teardown is automatic.

Each feature is ~30–50 lines to the same contract.

### Rollout status

| Fixture type | Modules |
| ------------ | ------- |
| Shared engine (`managed_resource`) | memberships (reference), discounts, service_categories, gift_cards, coupon_packages, wash_extras, wash_books, custom_services |
| Own `managed_*` fixture in the module's `conftest.py` | wash_packages, sites, customers, users, user_roles, employees, bank_drop, kiosk_settings, pos_settings, tunnel_settings, gas_pump_settings |

## Ticket QA log

Results of manually tested tickets, and whether each one should be automated, are recorded in
[`docs/ticket_automation_log.md`](docs/ticket_automation_log.md).

## Roadmap / Known Limitations

- **Backend purge**: with no product delete, deactivated/managed records persist.
  A backend cleanup API/DB-purge (platform-team dependency) would unlock true
  create-fresh-per-run isolation and reaping of `AUTOTEST` data.
- **Admin Portal coverage (2026-09-27)**: covered vs pending tests for the
  full and smoke suites, known failures and product bugs, in
  [`docs/admin_test_coverage.md`](docs/admin_test_coverage.md).
- **Superadmin coverage (frozen 2026-09-27)**: covered vs pending tests for the
  full and smoke suites, with the next action per gap, are tracked in
  [`docs/superadmin_test_coverage.md`](docs/superadmin_test_coverage.md).
- **Cross-browser**: only Chrome is wired up today.
- **Allure history/trends**: enable by publishing `allure-report` with history
  to GitHub Pages (or an Allure server) from CI.
