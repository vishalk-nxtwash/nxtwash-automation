import time

import allure
import pytest

pytestmark = [
    allure.epic("POS App"),
    allure.feature("Cashier Menu"),
]

_GATED_ITEMS = ["Clock in / out", "Open register", "Bank drop", "Print EOD receipt"]
_ALWAYS_ENABLED_ITEMS = ["Settings", "Change user", "Log out"]


# ── Menu ─────────────────────────────────────────────────────────────────────

@allure.story("Menu")
@allure.title("PA-CSM-MEN-001 Clicking the Cashier tile opens the dropdown")
@pytest.mark.smoke
def test_cashier_tile_opens_dropdown(pos_home):
    pos_home.open_cashier_menu()
    items = pos_home.get_cashier_menu_items()
    assert items, "Cashier dropdown should list at least one item once opened"


@allure.story("Menu")
@allure.title("PA-CSM-MEN-002 Dropdown lists Clock in/out, Open register, Bank drop, "
                "Print EOD receipt, Settings, Change user, Log out and a version label")
@pytest.mark.smoke
def test_dropdown_lists_all_expected_items(pos_home):
    pos_home.open_cashier_menu()
    items = pos_home.get_cashier_menu_items()
    for expected in _GATED_ITEMS + _ALWAYS_ENABLED_ITEMS:
        assert expected in items, "Expected %r in cashier menu, got: %s" % (expected, items)
    assert pos_home.get_cashier_menu_version().startswith("v")


@allure.story("Menu")
@allure.title("PA-CSM-MEN-003 Cashier menu version matches the Settings screen version")
@pytest.mark.regression
def test_menu_version_matches_settings_version(pos_home, browser):
    pos_home.open_cashier_menu()
    menu_version = pos_home.get_cashier_menu_version()  # "v2.17.42"

    browser.get("https://devpos.nxtwash.com/settings")
    from pages.pos_app.pos_settings_page import PosSettingsPage
    settings_page = PosSettingsPage(browser)
    settings_page.wait_for_loaded()
    settings_version = settings_page.get_version_text()  # "Version: 2.17.42"

    assert menu_version.lstrip("v") == settings_version.split(":")[1].strip(), (
        "Version mismatch: menu=%r settings=%r" % (menu_version, settings_version)
    )


@allure.story("Menu")
@allure.title("PA-CSM-MEN-004 Clicking outside the dropdown closes it")
@pytest.mark.extended
def test_click_outside_closes_dropdown(pos_home):
    pos_home.open_cashier_menu()
    assert pos_home.get_cashier_menu_items()
    pos_home.close_cashier_menu()
    time.sleep(0.5)
    assert pos_home.get_cashier_menu_items() == [], "Dropdown should be closed after an outside click"


# ── Menu State ───────────────────────────────────────────────────────────────

@allure.story("Menu State")
@allure.title("PA-CSM-MS-001 Clock in/out, Open register, Bank drop, Print EOD receipt "
                "are disabled before a POS configuration is selected")
@pytest.mark.regression
@pytest.mark.parametrize("item", _GATED_ITEMS)
def test_gated_items_disabled_before_config(pos_home, item):
    pos_home.open_cashier_menu()
    assert pos_home.cashier_menu_item_is_disabled(item), "%r should be disabled pre-config" % item


@allure.story("Menu State")
@allure.title("PA-CSM-MS-002 Settings, Change user, Log out are enabled before a "
                "POS configuration is selected")
@pytest.mark.smoke
@pytest.mark.parametrize("item", _ALWAYS_ENABLED_ITEMS)
def test_always_enabled_items_enabled_before_config(pos_home, item):
    pos_home.open_cashier_menu()
    assert not pos_home.cashier_menu_item_is_disabled(item), "%r should stay enabled pre-config" % item


@allure.story("Menu State")
@allure.title("PA-CSM-MS-003 Clock in/out becomes enabled after a POS configuration is selected")
@pytest.mark.regression
def test_clock_in_out_enabled_after_config(pos_home_configured):
    pos_home_configured.open_cashier_menu()
    assert not pos_home_configured.cashier_menu_item_is_disabled("Clock in / out")


@pytest.mark.skip(
    reason="PA-CSM-MS-004: Automation=No per sheet — Clock in/out, Open register, Bank "
           "drop and Print EOD receipt each have their own separate activation step; "
           "detailed coverage belongs to the (not yet built) Employees / Bank Drops / "
           "Cash Report sheets, not this one."
)
def test_gated_items_enabled_independently_by_own_step():
    """PA-CSM-MS-004 — each gated item is enabled independently by its own step."""
    pass


# ── Settings / Change User / Log Out ────────────────────────────────────────

@allure.story("Settings")
@allure.title("PA-CSM-SET-001 'Settings' navigates to devpos.nxtwash.com/settings")
@pytest.mark.smoke
def test_settings_navigates_to_settings_url(pos_home, browser):
    pos_home.open_cashier_menu()
    pos_home.click_cashier_menu_item("Settings")
    assert browser.current_url.rstrip("/") == "https://devpos.nxtwash.com/settings"


@allure.story("Change User")
@allure.title("PA-CSM-CU-001 'Change user' opens the employee-code switch screen")
@pytest.mark.regression
def test_change_user_opens_switch_screen(pos_home):
    pos_home.open_change_user()
    assert pos_home.get_change_user_heading() == "Change user with employee code"


@allure.story("Log Out")
@allure.title("PA-CSM-LO-001 Log out ends the session; back button does not restore it")
@pytest.mark.regression
def test_log_out_ends_session_back_does_not_restore(pos_home, browser):
    pos_home.open_cashier_menu()
    pos_home.click_cashier_menu_item("Log out")

    from selenium.webdriver.support.ui import WebDriverWait
    WebDriverWait(browser, 15).until(lambda d: "/login" in d.current_url)

    browser.back()
    time.sleep(2)
    assert "/login" in browser.current_url, (
        "Browser back after log out should not restore the authenticated home, got: %s"
        % browser.current_url
    )


@pytest.mark.skip(
    reason="PA-CSM-LO-002: Automation=No per sheet — documents device-level persistence "
           "of the POS configuration across log out/in; no assertion specified to script."
)
def test_pos_config_persists_across_logout_login():
    """PA-CSM-LO-002 — selected POS configuration survives log out / log in."""
    pass


@pytest.mark.skip(
    reason="PA-CSM-CIO-001: Automation=No per sheet — placeholder pending its own "
           "Employees-flow sheet."
)
def test_clock_in_out_end_to_end():
    """PA-CSM-CIO-001 — Clock in / out end-to-end."""
    pass


@pytest.mark.skip(
    reason="PA-CSM-REG-001: Automation=No per sheet — placeholder pending its own "
           "Bank Drops / Cash Report sheet."
)
def test_open_register_bank_drop_print_eod_end_to_end():
    """PA-CSM-REG-001 — Open register / Bank drop / Print EOD receipt end-to-end."""
    pass
