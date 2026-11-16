import allure
import pytest

from pages.pos_app.pos_login_page import PosLoginPage
from tests.pos_app.conftest import POS_COMPANY_NAME

pytestmark = [
    allure.epic("POS App"),
    allure.feature("Access"),
]

_APP_OPTIONS = ["Admin Portal", "POS App", "Tunnel App", "NxtCRM App", "NxtTrack App", "Close"]
_DOMAIN_OPTIONS = ["POS Production", "POS Staging", "Back", "Close"]


# ── SAP Launch ───────────────────────────────────────────────────────────────

@allure.story("SAP Launch")
@allure.title("PA-ACC-SL-001 Companies row shows a 'Login to' button")
@pytest.mark.smoke
def test_login_to_button_present_on_company_row(companies_page):
    companies_page.filter_by_company_name(POS_COMPANY_NAME)
    row_actions = companies_page.get_row_actions(POS_COMPANY_NAME)
    assert any("Login to" in label for label in row_actions), (
        "Expected a 'Login to' button on %s's row, got: %s"
        % (POS_COMPANY_NAME, row_actions)
    )


@allure.story("SAP Launch")
@allure.title("PA-ACC-SL-002 'Login to' opens 'Select app to login' with all app options")
@pytest.mark.smoke
def test_login_to_opens_app_selection_modal(companies_page):
    companies_page.filter_by_company_name(POS_COMPANY_NAME)
    companies_page.click_login_to(POS_COMPANY_NAME)
    options = companies_page.get_login_dialog_options()
    for expected in _APP_OPTIONS:
        assert expected in options, "Expected %r in dialog options, got: %s" % (expected, options)
    companies_page.dismiss_login_dialog()


@allure.story("SAP Launch")
@allure.title("PA-ACC-SL-003 'POS App' opens 'Select domain to login'")
@pytest.mark.smoke
def test_pos_app_opens_domain_selection_modal(pos_launcher, companies_page):
    pos_launcher.open_app_selection(POS_COMPANY_NAME)
    pos_launcher.select_app("POS App")
    options = pos_launcher.get_dialog_options()
    for expected in _DOMAIN_OPTIONS:
        assert expected in options, "Expected %r in domain options, got: %s" % (expected, options)
    companies_page.dismiss_login_dialog()


@allure.story("SAP Launch")
@allure.title("PA-ACC-SL-004 'POS Staging' lands authenticated on devpos.nxtwash.com")
@pytest.mark.smoke
def test_pos_staging_lands_authenticated(pos_home, browser):
    assert browser.current_url.startswith("https://devpos.nxtwash.com/")
    cashier_name = pos_home.get_cashier_name()
    assert cashier_name, "Cashier tile should show the SAP user's name, got empty text"


@allure.story("SAP Launch")
@allure.title("PA-ACC-SL-005 POS home loads the launched company's own data, not another company's")
@pytest.mark.smoke
def test_pos_home_loads_only_launched_company_data(pos_home):
    """Guards against cross-tenant leakage on launch.

    Full tenant-isolation coverage (another company's POS configs must not
    appear in the Config Select dropdown) belongs to PA-CFG-DRO-003 once that
    tab is scripted — this only confirms the launch itself completes cleanly
    into a real, non-error home for the company that was launched.
    """
    cashier_name = pos_home.get_cashier_name()
    assert cashier_name and "undefined" not in cashier_name.lower()
    # A cross-tenant/half-authenticated landing would show stale/error header
    # state instead of the real default (fresh config, register never opened).
    assert pos_home.get_cash_register_status() == "Closed"
    assert pos_home.get_car_count() == "0"


@allure.story("SAP Launch")
@allure.title("PA-ACC-SL-006 'Back' on the domain modal returns to 'Select app to login'")
@pytest.mark.extended
def test_back_on_domain_modal_returns_to_app_selection(pos_launcher, companies_page):
    pos_launcher.open_app_selection(POS_COMPANY_NAME)
    pos_launcher.select_app("POS App")
    pos_launcher.click_back()
    options = pos_launcher.get_dialog_options()
    for expected in _APP_OPTIONS:
        assert expected in options, "Expected %r after Back, got: %s" % (expected, options)
    companies_page.dismiss_login_dialog()


@allure.story("SAP Launch")
@allure.title("PA-ACC-SL-007 'Close' dismisses either modal without navigating")
@pytest.mark.extended
def test_close_dismisses_modal_without_navigating(pos_launcher, companies_page, browser):
    original_url = browser.current_url

    pos_launcher.open_app_selection(POS_COMPANY_NAME)
    companies_page.dismiss_login_dialog()
    assert browser.current_url == original_url

    pos_launcher.open_app_selection(POS_COMPANY_NAME)
    pos_launcher.select_app("POS App")
    companies_page.dismiss_login_dialog()
    assert browser.current_url == original_url


@pytest.mark.skip(
    reason="PA-ACC-SL-008: Automation=No per sheet — 'POS Production' launches the "
           "real production POS. Verify-target-only, never run in CI. Not Scheduled (Deferred)."
)
def test_pos_production_launches_pos_nxtwash_com():
    """PA-ACC-SL-008 — 'POS Production' redirects to pos.nxtwash.com."""
    pass


# ── Direct URL ───────────────────────────────────────────────────────────────

@allure.story("Direct URL")
@allure.title("PA-ACC-DU-001 Opening devpos.nxtwash.com with no session shows the login screen")
@pytest.mark.regression
def test_direct_url_no_session_shows_login(browser):
    browser.get("https://devpos.nxtwash.com/")
    login_page = PosLoginPage(browser)
    login_page.wait_for_login_redirect()
    assert login_page.is_on_login_page(), (
        "Expected a redirect to /login, got: %s" % browser.current_url
    )
    login_page.wait_for_loaded()
    assert login_page.is_loaded(), "Login form should be visible with no session"


@allure.story("Direct URL")
@allure.title("PA-ACC-DU-002 Opening devpos.nxtwash.com/settings with no session redirects to login")
@pytest.mark.regression
def test_direct_settings_url_no_session_redirects_to_login(browser):
    browser.get("https://devpos.nxtwash.com/settings")
    login_page = PosLoginPage(browser)
    login_page.wait_for_login_redirect()
    assert login_page.is_on_login_page(), (
        "Expected /settings deep link with no session to redirect to /login, got: %s"
        % browser.current_url
    )


@allure.story("Direct URL")
@allure.title("PA-ACC-DU-003 Session persists on page reload after SAP launch")
@pytest.mark.regression
def test_session_persists_on_reload(pos_home, browser):
    browser.refresh()
    pos_home.wait_for_loaded()
    assert browser.current_url.rstrip("/") == "https://devpos.nxtwash.com"
    assert pos_home.get_cashier_name(), "Cashier should still be shown after reload"


@pytest.mark.skip(
    reason="PA-ACC-DU-004: Automation=No per sheet — document-only. POS configuration "
           "appears to be stored per-browser (local storage); confirm with product before scripting."
)
def test_second_tab_shares_session_and_pos_configuration():
    """PA-ACC-DU-004 — opening POS in a second tab shares session + config."""
    pass


# ── Environment Banner ───────────────────────────────────────────────────────

@allure.story("Environment Banner")
@allure.title("PA-ACC-EB-001 Staging shows the Development Environment banner")
@pytest.mark.regression
def test_staging_shows_dev_environment_banner(pos_home):
    """[Resolved with product 2026-11-17] 'POS Staging' (SAP) = Development
    environment by design — this banner is the expected, correct state."""
    assert pos_home.banner_is_visible()
    assert pos_home.get_banner_link_href() == "https://pos.nxtwash.com/"


@allure.story("Environment Banner")
@allure.title("PA-ACC-EB-002 Banner X dismisses it without breaking the layout")
@pytest.mark.extended
def test_banner_close_dismisses_without_overlap(pos_home):
    pos_home.dismiss_banner()
    assert not pos_home.banner_is_visible()
    # Layout didn't break/overlap: the search field is still interactable.
    assert pos_home.get_search_placeholder() == "Search / scan services"


@pytest.mark.skip(
    reason="PA-ACC-EB-003: Automation=No per sheet (open question on intended behaviour). "
           "Observed live 2026-11-17: dismissing the banner does NOT persist across a "
           "reload — it reappears. Not yet confirmed whether that's intended; flag to "
           "product before scripting a real assertion either way."
)
def test_banner_dismissal_persists_across_reload():
    """PA-ACC-EB-003 — banner dismissal persistence across navigation/reload."""
    pass
