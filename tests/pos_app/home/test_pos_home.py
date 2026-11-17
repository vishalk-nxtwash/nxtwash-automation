import re
import time

import allure
import pytest

pytestmark = [
    allure.epic("POS App"),
    allure.feature("Home"),
]


# ── Page Load / Header ───────────────────────────────────────────────────────

@allure.story("Page Load")
@allure.title("PA-HOM-PL-001 POS home loads with header, left nav and search field")
@pytest.mark.smoke
def test_home_loads_with_core_layout(pos_home):
    assert pos_home.get_search_placeholder() == "Search / scan services"
    assert set(["Scan", "Customers", "Discounts", "Wash Queue", "Transactions"]).issubset(
        set(pos_home.get_left_nav_items())
    )


@allure.story("Header")
@allure.title("PA-HOM-HEA-001 Header shows all expected tiles")
@pytest.mark.smoke
def test_header_shows_all_tiles(pos_home):
    assert pos_home.get_cashier_name()
    assert pos_home.get_cash_register_status()
    assert pos_home.get_car_count() is not None
    assert pos_home.get_drawer_balance()
    assert pos_home.get_date_text()
    assert pos_home.get_time_text()
    assert pos_home.get_scanning_lp_status()
    assert pos_home.get_ticket_value() == "----"


@allure.story("Header")
@allure.title("PA-HOM-HEA-002 Cashier tile shows the logged-in SAP user's name")
@pytest.mark.smoke
def test_cashier_tile_shows_sap_user_name(pos_home):
    assert pos_home.get_cashier_name() == "Vishal Kumar"


@allure.story("Header")
@allure.title("PA-HOM-HEA-003 Cash register shows 'Closed' when not opened")
@pytest.mark.regression
def test_cash_register_shows_closed(pos_home):
    assert pos_home.get_cash_register_status() == "Closed"


@allure.story("Header")
@allure.title("PA-HOM-HEA-004 Car count shows 0 on a fresh session")
@pytest.mark.regression
def test_car_count_is_zero(pos_home):
    assert pos_home.get_car_count() == "0"


@allure.story("Header")
@allure.title("PA-HOM-HEA-005 Drawer balance shows $0.00 when register is closed")
@pytest.mark.regression
def test_drawer_balance_is_zero(pos_home):
    assert pos_home.get_drawer_balance() == "$0.00"


@allure.story("Header")
@allure.title("PA-HOM-HEA-006 Date/time tile shows current date/time and ticks forward")
@pytest.mark.regression
def test_date_time_tile_ticks_forward(pos_home, browser):
    """[Resolved with product 2026-11-17] POS operation uses device local
    time, not company/site timezone — confirmed intended."""
    date_text = pos_home.get_date_text()
    assert re.match(r"\d{1,2} \w{3} \d{4}", date_text), "Unexpected date format: %r" % date_text
    time_text_1 = pos_home.get_time_text()
    assert re.match(r"\d{1,2}:\d{2}(AM|PM)", time_text_1), "Unexpected time format: %r" % time_text_1

    time.sleep(61)
    browser.refresh()
    pos_home.wait_for_loaded()
    time_text_2 = pos_home.get_time_text()
    assert time_text_2 != time_text_1, (
        "Time tile did not change after 61s — got %r both times" % time_text_1
    )


@pytest.mark.skip(
    reason="PA-HOM-TIM-001: Automation=No per sheet — open question on which POS features "
           "use company timezone instead of device time; needs that list from product before "
           "a parametrised test can be written."
)
def test_company_timezone_features_use_company_tz():
    """PA-HOM-TIM-001 — features using company timezone show that TZ, not device time."""
    pass


@allure.story("Timezone")
@allure.title("PA-HOM-TIM-002 Header clock follows a device timezone change")
@pytest.mark.extended
def test_header_clock_follows_device_timezone(pos_home, browser):
    browser.execute_cdp_cmd("Emulation.setTimezoneOverride", {"timezoneId": "America/Chicago"})
    browser.refresh()
    pos_home.wait_for_loaded()
    chicago_time = pos_home.get_time_text()

    browser.execute_cdp_cmd("Emulation.setTimezoneOverride", {"timezoneId": "Asia/Kolkata"})
    browser.refresh()
    pos_home.wait_for_loaded()
    kolkata_time = pos_home.get_time_text()

    assert chicago_time != kolkata_time, (
        "Header time did not change between America/Chicago and Asia/Kolkata "
        "device timezones — got %r both times" % chicago_time
    )


@allure.story("Header")
@allure.title("PA-HOM-HEA-007 Scanning LP shows Disconnected before a POS configuration is selected")
@pytest.mark.regression
def test_scanning_lp_disconnected_before_config(pos_home):
    assert pos_home.get_scanning_lp_status() == "Disconnected"
    assert pos_home.scanning_lp_is_disabled()


@allure.story("Header")
@allure.title("PA-HOM-HEA-008 Scanning LP shows Connected after a POS configuration is selected")
@pytest.mark.regression
def test_scanning_lp_connected_after_config(pos_home_configured):
    pos_home_configured.wait_for_scanning_lp_connected()
    assert pos_home_configured.get_scanning_lp_status() == "Connected"


@allure.story("Header")
@allure.title("PA-HOM-HEA-009 Ticket tile shows '----' when no ticket is active")
@pytest.mark.regression
def test_ticket_tile_shows_placeholder(pos_home):
    assert pos_home.get_ticket_value() == "----"


@allure.story("Header")
@allure.title("PA-HOM-HEA-010 Home icon from another screen returns to POS home")
@pytest.mark.smoke
def test_home_icon_returns_to_home(pos_home, browser):
    browser.get("https://devpos.nxtwash.com/settings")
    pos_home.go_home()
    assert browser.current_url.rstrip("/") == "https://devpos.nxtwash.com"


# ── Left Nav ─────────────────────────────────────────────────────────────────

@allure.story("Left Nav")
@allure.title("PA-HOM-LN-001 Left nav shows Scan, Customers, Discounts, Wash Queue, Transactions")
@pytest.mark.smoke
def test_left_nav_shows_expected_items(pos_home):
    items = pos_home.get_left_nav_items()
    for expected in ["Scan", "Customers", "Discounts", "Wash Queue", "Transactions"]:
        assert expected in items, "Expected %r in left nav, got: %s" % (expected, items)


@allure.story("Left Nav")
@allure.title("PA-HOM-LN-002 Each left nav item opens without error")
@pytest.mark.regression
@pytest.mark.parametrize("item", ["Scan", "Customers", "Discounts", "Wash Queue", "Transactions"])
def test_left_nav_item_opens_without_error(pos_home_configured, browser, item):
    # Each parametrized case gets its own fresh browser/session (function-scoped
    # `browser` fixture) — no need to navigate back home afterward, and doing so
    # can itself fail when the item opened a modal that overlaps the home icon.
    pos_home_configured.click_left_nav_item(item)
    time.sleep(1)
    assert pos_home_configured.get_visible_error() is None, (
        "Opening %r left nav item surfaced an error" % item
    )


@pytest.mark.skip(
    reason="PA-HOM-LN-003: Automation=No per sheet — the right-edge collapsible panel's "
           "purpose is still an open question for product (tracked as a 'Still open' row "
           "on the sheet)."
)
def test_right_edge_arrow_panel_is_clickable():
    """PA-HOM-LN-003 — right-edge back-arrow panel is visible and clickable."""
    pass


# ── Search ───────────────────────────────────────────────────────────────────

@allure.story("Search")
@allure.title("PA-HOM-SEA-001 Search field shows its placeholder and is focused on load")
@pytest.mark.regression
def test_search_field_placeholder_and_autofocus(pos_home):
    assert pos_home.get_search_placeholder() == "Search / scan services"
    assert pos_home.search_is_focused(), "Search field should be autofocused on load"


@allure.story("Search")
@allure.title("PA-HOM-SEA-002 Search by exact service name returns that service tile")
@pytest.mark.regression
def test_search_exact_service_name(pos_home_configured):
    pos_home_configured.enter_search("vk wash 2 package")
    time.sleep(1.5)
    names = pos_home_configured.get_search_result_names()
    assert names == ["vk wash 2 package"], "Expected only the exact match, got: %s" % names


@allure.story("Search")
@allure.title("PA-HOM-SEA-003 Search by partial name returns all matches across categories")
@pytest.mark.regression
def test_search_partial_name_matches_across_categories(pos_home_configured):
    pos_home_configured.enter_search("VK")
    time.sleep(1.5)
    names = pos_home_configured.get_search_result_names()
    assert len(names) > 1, "Expected multiple 'VK'-matching tiles, got: %s" % names


@allure.story("Search")
@allure.title("PA-HOM-SEA-004 Search is case-insensitive")
@pytest.mark.extended
def test_search_is_case_insensitive(pos_home_configured):
    pos_home_configured.enter_search("VK WASH 2 PACKAGE")
    time.sleep(1.5)
    names = pos_home_configured.get_search_result_names()
    assert names == ["vk wash 2 package"], "Expected a case-insensitive match, got: %s" % names


@allure.story("Search")
@allure.title("PA-HOM-SEA-005 Search with a non-matching term shows empty state, no error")
@pytest.mark.extended
def test_search_non_matching_term_shows_empty_state(pos_home_configured):
    pos_home_configured.enter_search("zzznonexistentservicezzz")
    time.sleep(1.5)
    assert pos_home_configured.get_search_result_names() == []
    assert pos_home_configured.get_visible_error() is None


@allure.story("Search")
@allure.title("PA-HOM-SEA-006 Clearing search restores the default home category view")
@pytest.mark.extended
def test_clearing_search_restores_default_view(pos_home_configured):
    default_tab = pos_home_configured.get_active_category_tab()
    pos_home_configured.enter_search("vk wash 2 package")
    time.sleep(1.5)
    pos_home_configured.clear_search()
    time.sleep(1.5)
    assert pos_home_configured.get_active_category_tab() == default_tab
    assert len(pos_home_configured.get_product_tiles()) > 1


@pytest.mark.skip(
    reason="PA-HOM-SEA-007: Automation=Pending per sheet but needs a service with a "
           "confirmed barcode configured in Admin (Future Dependency: Services) — no such "
           "barcode-configured test service has been confirmed on vktestcompany yet."
)
def test_scanning_barcode_selects_service():
    """PA-HOM-SEA-007 — scanning/typing a service barcode + Enter selects it."""
    pass


@allure.story("Search")
@allure.title("PA-HOM-SEA-008 Special characters and very long input do not break search")
@pytest.mark.extended
def test_search_special_characters_and_long_input(pos_home_configured):
    pos_home_configured.enter_search("!@#$%^&*()_+" + "a" * 200)
    time.sleep(1.5)
    assert pos_home_configured.get_visible_error() is None


@pytest.mark.skip(
    reason="PA-HOM-SEA-009: needs an Admin-side service deactivation + Update content "
           "round trip (Future Dependency: Services) — cross-app setup not yet built for "
           "this suite; revisit alongside the Update Content tab's Admin-mutation tests."
)
def test_inactive_service_not_in_search_results():
    """PA-HOM-SEA-009 — a service deactivated in Admin doesn't appear in POS search."""
    pass
