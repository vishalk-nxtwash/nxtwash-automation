import datetime
import logging
import os
import re
import shutil

import pytest

# Re-export the browser fixture so every test can request `browser`.
from fixtures.browser import browser  # noqa: F401

try:  # Allure is optional; failure artifacts still land on disk without it.
    import allure
except ImportError:  # pragma: no cover
    allure = None


LOG = logging.getLogger("nxtwash")

SCREENSHOTS_DIR = "reports/screenshots"
LOGS_DIR = "reports/logs"


def pytest_addoption(parser):
    parser.addoption(
        "--single-window",
        action="store_true",
        default=False,
        help="Reuse one browser window for grouped screen suites",
    )
    parser.addoption(
        "--headless",
        action="store_true",
        default=False,
        help="Run Chrome in headless mode (recommended for CI)",
    )
    parser.addoption(
        "--env",
        action="store",
        default=None,
        choices=["staging", "production"],
        help="Target environment (default: staging, or TEST_ENV)",
    )


def _patch_pytest_ast_source():
    # Python 3.11.0-3.11.3 CPython bug: ast.parse raises SystemError on deeply
    # nested source files.  Pytest's _code/code.py calls getstatementrange_ast
    # (imported into its own namespace) when formatting failure tracebacks.  By
    # patching the name in that module we convert SystemError → IndexError, which
    # pytest already handles gracefully, before it can propagate to third-party
    # plugins (pytest-html, pytest-rerunfailures) that call outcome.get_result()
    # and would re-raise it as INTERNALERROR.
    try:
        import _pytest._code.code as _code_mod

        _orig = _code_mod.getstatementrange_ast

        def _safe(*args, **kwargs):
            try:
                return _orig(*args, **kwargs)
            except SystemError:
                # getsource() catches SyntaxError and falls back gracefully;
                # IndexError is NOT caught in this pytest version and propagates.
                raise SyntaxError("ast.parse failed: Python 3.11 CPython AST bug")

        _code_mod.getstatementrange_ast = _safe
    except (ImportError, AttributeError):
        pass


def pytest_configure(config):
    _patch_pytest_ast_source()

    # Propagate the chosen environment so ConfigManager picks it up everywhere.
    env = config.getoption("--env") or os.getenv("TEST_ENV", "staging")
    os.environ["TEST_ENV"] = env

    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    os.makedirs(LOGS_DIR, exist_ok=True)

    # Ship the Allure "Categories" definition into the results dir so buckets
    # like "Known product defects" render even after results are cleared.
    alluredir = config.getoption("--alluredir", default=None)
    categories_src = os.path.join(
        os.path.dirname(__file__), "allure-categories.json"
    )
    if alluredir and os.path.exists(categories_src):
        os.makedirs(alluredir, exist_ok=True)
        shutil.copyfile(
            categories_src, os.path.join(alluredir, "categories.json")
        )

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(os.path.join(LOGS_DIR, "test_run.log")),
        ],
    )
    config.addinivalue_line(
        "markers",
        "visual: capture an end-of-test screenshot into the Allure report "
        "(on pass or fail), for visually validating a flow against the spec",
    )

    LOG.info("Test run starting against '%s' environment", env)


# --------------------------------------------------------------------------- #
# Quarantine: known-failing tests stabilized as xfail(strict=False) so the
# suite stays green while each is fixed individually. strict=False means a test
# that starts passing is reported xpass (not a failure), so entries are safe to
# leave until fixed. Remove an entry the moment its test is fixed.
# Tracking + root-cause notes: docs/admin_test_burndown.md
# --------------------------------------------------------------------------- #
_QUARANTINE_TIMING_REASON = (
    "Headless post-save/navigation timeout (grid/iframe re-render race); "
    "reproduces locally. Pending individual fix — see docs/admin_test_burndown.md"
)

# Post-save / grid-reload timing races (one nodeid fragment per test).
_QUARANTINE_TIMING = (
    # test_edit_service_category_name stays skip-marked in source (separate
    # "app no longer auto-redirects" investigation) — this entry is inert
    # either way, left as-is to minimize this diff.
    "test_service_categories_positive.py::test_edit_service_category_name",
    # The other 10 service_categories entries were removed: save_new/changes
    # _and_return_to_list() (service_categories_page.py) now waits for the
    # app's own save signal and force-navigates back to the list instead of
    # trusting wait_for_list_loaded() to survive the iframe/grid re-render —
    # same fix already proven for wash_packages. See the NXTDEV-2320 commit
    # that removed these for the validation run that confirmed it.
    "test_memberships_search_filter.py::test_memberships_partial_search",
    "test_memberships_search_filter.py::test_memberships_clear_search_restores_records",
    "test_memberships_search_filter.py::test_memberships_search_with_surrounding_spaces",
    # All 8 wash_packages entries removed (NXTDEV-2320): 5 were already fixed
    # and just never un-quarantined (confirmed passing as-is); the other 3
    # had real, distinct bugs unrelated to this generic timing-race label —
    # see the NXTDEV-2320 commits that fixed each one individually.
    # Overview tests carry their own in-code xfail(strict=False) markers
    # (legacy Overview iframe), so they are not listed here.
)

# Known script/data issues with specific root causes (nodeid fragment -> reason).
_QUARANTINE_SCRIPT = {
    "test_memberships_redemption.py::test_redeem_at_multiple_locations_persists":
        "MB-RDM-002 test-data issue: the service is only configured at one staging "
        "location, so multi-location redemption cannot be exercised.",
    "test_sites_validation.py::test_create_site_validation_invalid_email_formats":
        "Site create form appears to accept invalid email formats (abc@, abc, "
        "abc@yopmail). Investigate product-side email validation before un-xfail.",
    # test_wash_extras_edit.py's two affected tests (WE-EDT-001/002) carry their
    # own in-code xfail with the confirmed root cause — see
    # _LOCATION_PRICE_REACT_STATE_REASON there, shared with WE-PRC-002/WE-LCM-001
    # in test_wash_extras_site_assignment.py. Not tracked here to avoid
    # duplicating the same reason in two places.
}


def pytest_itemcollected(item):
    # Serialize tests sharing a managed_resource fixture (tests/admin_portal/
    # _managed.py) onto one xdist worker. These fixtures point every test at
    # ONE shared staging record with no delete; under --dist loadgroup two
    # workers editing it concurrently race (last write wins). xdist_group
    # pins same-named-group tests to a single worker, so they run in
    # sequence instead of racing. Covers every managed_* fixture by naming
    # convention alone — no per-module wiring needed.
    #
    # Must run here, not in pytest_collection_modifyitems: pytest-xdist
    # derives a test's group assignment from its nodeid at per-item
    # collection time, before modifyitems hooks run — a marker added there
    # is visible on the item but never reaches xdist's scheduler.
    #
    # A test can request more than one managed_* fixture at once (e.g.
    # kiosk_settings' managed_kiosk_form(browser, managed_kiosk)). Adding one
    # mark per fixture name made xdist treat that as a NEW, uniquely-combined
    # group distinct from either fixture's own group on its own (see
    # test_memberships_validation.py's test_duplicate_barcode_is_rejected
    # comment, confirmed via CI evidence there) — so e.g. kiosk_settings' 52
    # managed_kiosk_form tests were never mutually exclusive with its 19
    # managed_kiosk-only tests, despite both touching the same managed_kiosk
    # record (same latent gap in pos_settings/managed_pos_form,
    # tunnel_settings/managed_tunnel_form, employees/managed_shift). Fix: add
    # exactly ONE mark per item — the fixture at the root of its own
    # managed_* dependency chain (the one with no other managed_* fixture as
    # a direct argument) — so a derived fixture's tests land in its base
    # fixture's group instead of a separate combined one.
    managed = [name for name in item.fixturenames if name.startswith("managed_")]
    if not managed:
        return
    managed_set = set(managed)
    root = managed[0]
    for name in managed:
        fixturedefs = item._fixtureinfo.name2fixturedefs.get(name)
        argnames = fixturedefs[-1].argnames if fixturedefs else ()
        if not any(dep in managed_set for dep in argnames):
            root = name
            break
    item.add_marker(pytest.mark.xdist_group(name=root))


def pytest_collection_modifyitems(config, items):
    # Auto-tag tests by location so `-m admin/superadmin/smoke` works suite-wide.
    for item in items:
        path = str(item.fspath).replace(os.sep, "/")
        nodeid = item.nodeid.replace(os.sep, "/")

        if "/tests/admin_portal/" in path:
            item.add_marker(pytest.mark.admin)
        if "/tests/superadmin/" in path:
            item.add_marker(pytest.mark.superadmin)
        if "/tests/pos_app/" in path:
            item.add_marker(pytest.mark.pos)

        # Smoke is opt-in via explicit @pytest.mark.smoke only (curated core
        # checks per module). The old path rule (/login/, *_positive, *_smoke)
        # marked whole files and bloated admin smoke to 500+ tests.

        # Quarantine known-failing tests (kept green via xfail until fixed).
        if any(fragment in nodeid for fragment in _QUARANTINE_TIMING):
            item.add_marker(
                pytest.mark.xfail(reason=_QUARANTINE_TIMING_REASON, strict=False)
            )
        for fragment, reason in _QUARANTINE_SCRIPT.items():
            if fragment in nodeid:
                item.add_marker(pytest.mark.xfail(reason=reason, strict=False))
                break


def _safe_name(nodeid):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", nodeid)


def _attach_screenshot(driver, name):
    """Save a PNG to ``screenshots/`` and attach it to the Allure report.

    Shared by the on-demand ``screenshot`` fixture and the failure/visual hooks.
    Returns the file path, or None if capture failed.
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    base = "%s_%s" % (_safe_name(name), timestamp)
    png_path = os.path.join(SCREENSHOTS_DIR, base + ".png")

    try:
        driver.save_screenshot(png_path)
        if allure is not None:
            allure.attach.file(
                png_path,
                name=name,
                attachment_type=allure.attachment_type.PNG,
            )
        return png_path
    except Exception as error:  # noqa: BLE001
        LOG.warning("Could not capture screenshot '%s': %s", name, error)
        return None


@pytest.fixture
def screenshot(browser):
    """Capture a named screenshot into the Allure report at any point in a test.

    Usage:
        def test_x(browser, screenshot):
            ...
            screenshot("filtered grid")   # appears as a step + attachment
    """
    def _capture(name):
        if allure is not None:
            with allure.step("Screenshot: %s" % name):
                return _attach_screenshot(browser, name)
        return _attach_screenshot(browser, name)

    return _capture


def _capture_failure(item, driver):
    """Save a screenshot + page source on failure and attach to Allure.

    Bound every driver command here to a few seconds before doing anything
    else. If the driver is already unresponsive -- which is usually exactly
    why the test just failed -- capturing diagnostics about that same dead
    driver can otherwise hang for however much of pytest's global timeout
    budget happens to be left, and get SIGALRM-interrupted mid-hookwrapper.
    Confirmed in CI (AWS run 40348949806): that produced a pytest-xdist
    INTERNALERROR (`assert not crashitem`) from the signal landing inside
    this function's own driver.current_url call -- turning one ordinary
    test failure into a crashed worker that loses every other queued test's
    results. Diagnostics are a nice-to-have, not a correctness-critical
    path, so failing them fast is strictly better than risking this.
    """
    original_timeout = None
    try:
        original_timeout = driver.command_executor._client_config.timeout
        driver.command_executor._client_config.timeout = 5
    except Exception:  # noqa: BLE001
        pass

    try:
        url = driver.current_url
    except Exception:  # noqa: BLE001
        url = "unknown"
    LOG.error("Test FAILED: %s (url: %s)", item.nodeid, url)

    _attach_screenshot(driver, "failure-%s" % _safe_name(item.nodeid))

    # Backend errors the UI swallows (e.g. 499 "already exists" on save) are
    # the most common root cause and are invisible in the page — log them.
    from core.network_capture import failed_api_calls, format_failures
    try:
        api_failures = failed_api_calls(driver)
    except Exception:  # noqa: BLE001
        api_failures = []
    if api_failures:
        api_text = format_failures(api_failures)
        LOG.error("Failed API calls during test:\n%s", api_text)
        if allure is not None:
            allure.attach(
                api_text,
                name="failed_api_calls",
                attachment_type=allure.attachment_type.TEXT,
            )

    if original_timeout is not None:
        try:
            driver.command_executor._client_config.timeout = original_timeout
        except Exception:  # noqa: BLE001
            pass

    # Capture visible text from the active frame — error messages in this app
    # appear inside iframes, so page_source (outer shell) is nearly empty.
    try:
        from selenium.webdriver.common.by import By
        body_text = driver.find_element(By.TAG_NAME, "body").text
        if allure is not None:
            allure.attach(
                body_text,
                name="visible_page_text",
                attachment_type=allure.attachment_type.TEXT,
            )
        LOG.error("Visible page text at failure:\n%s", body_text[:2000])
    except Exception as _err:  # noqa: BLE001
        LOG.warning("Could not capture body text: %s", _err)

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base = "%s_%s" % (_safe_name(item.nodeid), timestamp)
    html_path = os.path.join(LOGS_DIR, base + ".html")

    try:
        page_source = driver.page_source
        with open(html_path, "w", encoding="utf-8") as handle:
            handle.write(page_source)
        if allure is not None:
            allure.attach(
                page_source,
                name="page_source",
                attachment_type=allure.attachment_type.HTML,
            )
            allure.attach(
                url, name="url", attachment_type=allure.attachment_type.TEXT
            )
    except Exception as error:  # noqa: BLE001
        LOG.warning("Could not capture page source: %s", error)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    try:
        report = outcome.get_result()
    except SystemError:
        # Python 3.11.0–3.11.3 has a CPython bug (AST constructor recursion
        # depth mismatch) that fires when pytest formats a traceback through
        # a source file with complex nested expressions.  Catching it here
        # prevents the INTERNALERROR that would otherwise crash the entire
        # suite; the test is still recorded as failed by pytest's inner
        # runner — we just skip our screenshot/capture step for that one.
        return

    if report.when not in ("setup", "call"):
        return

    driver = item.funcargs.get("browser") or getattr(item, "_browser_driver", None)
    if driver is None:
        return

    if report.failed:
        # Setup failures (fixture navigation/seeding) are captured too — most
        # data-state problems surface there, not in the test body.
        _capture_failure(item, driver)
    elif report.when != "call":
        return
    elif item.get_closest_marker("visual"):
        # Record the final on-screen state for visual spec validation.
        _attach_screenshot(driver, "final-state")
