import re
import time

import allure
import pytest

from pages.pos_app.pos_settings_page import PosSettingsPage

pytestmark = [
    allure.epic("POS App"),
    allure.feature("Update Content"),
]


@pytest.fixture
def pos_settings(pos_home, browser):
    browser.get("https://devpos.nxtwash.com/settings")
    page = PosSettingsPage(browser)
    page.wait_for_loaded()
    return page


@pytest.fixture
def pos_settings_configured(pos_home_configured, browser):
    browser.get("https://devpos.nxtwash.com/settings")
    page = PosSettingsPage(browser)
    page.wait_for_loaded()
    return page


# ── Sync ─────────────────────────────────────────────────────────────────────

@allure.story("Sync")
@allure.title("PA-UPD-SYN-001 Clicking Update content starts a sync")
@pytest.mark.smoke
def test_update_content_starts_sync(pos_settings_configured):
    # click_update_content() itself waits for the sync's own success toast —
    # comparing the 'Last update' text before/after is NOT reliable, since
    # it only has minute granularity (see PosSettingsPage.click_update_content).
    pos_settings_configured.click_update_content()
    assert re.match(r"Last update: ", pos_settings_configured.get_last_update_text())


@allure.story("Sync")
@allure.title("PA-UPD-SYN-002 After sync, 'Last update' shows a timestamp within ~1 minute of now")
@pytest.mark.smoke
def test_last_update_matches_current_time(pos_settings_configured):
    import datetime

    pos_settings_configured.click_update_content()
    subtitle = pos_settings_configured.get_last_update_text()
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4}) \| (\d{1,2}):(\d{2}) (AM|PM)", subtitle)
    assert match, "Unexpected 'Last update' format: %r" % subtitle

    month, day, year, hour, minute, meridiem = match.groups()
    hour = int(hour) % 12 + (12 if meridiem == "PM" else 0)
    shown = datetime.time(hour=hour % 24, minute=int(minute))
    now = datetime.datetime.now().time()
    shown_minutes = shown.hour * 60 + shown.minute
    now_minutes = now.hour * 60 + now.minute
    assert abs(shown_minutes - now_minutes) <= 2, (
        "Shown update time %s is more than ~1 minute from device time %s" % (shown, now)
    )


@allure.story("Sync")
@allure.title("PA-UPD-SYN-003 Last update date/time format is MM/DD/YYYY and h:mm AM/PM")
@pytest.mark.regression
def test_last_update_format(pos_settings_configured):
    pos_settings_configured.click_update_content()
    subtitle = pos_settings_configured.get_last_update_text()
    assert re.match(r"Last update: \d{1,2}/\d{1,2}/\d{4} \| \d{1,2}:\d{2} (AM|PM)$", subtitle), (
        "Unexpected format: %r" % subtitle
    )


@allure.story("Sync")
@allure.title("PA-UPD-SYN-004 Update content tile is disabled before a POS configuration is selected")
@pytest.mark.regression
def test_update_content_disabled_before_config(pos_settings):
    assert pos_settings.tile_is_disabled("Update content / settings")


@allure.story("Sync")
@allure.title("PA-UPD-SYN-005 Double-clicking Update does not start two parallel syncs")
@pytest.mark.extended
def test_double_click_does_not_double_sync(pos_settings_configured):
    tile = pos_settings_configured._tile("Update content / settings")
    pos_settings_configured.driver.execute_script(
        "arguments[0].click(); arguments[0].click();", tile
    )
    time.sleep(3)
    assert pos_settings_configured.get_visible_error() is None


@pytest.mark.skip(
    reason="PA-UPD-SYN-006: Automation=No per sheet — needs DevTools offline simulation "
           "during sync."
)
def test_sync_failure_offline_keeps_old_timestamp():
    """PA-UPD-SYN-006 — sync failure (offline) shows an error, keeps old timestamp."""
    pass


@pytest.mark.skip(
    reason="PA-UPD-AP-001: needs an Admin Portal service-create page object and a managed "
           "test service for this suite — not yet built for POS app testing; revisit once "
           "an Admin-side mutation helper exists here."
)
def test_new_admin_service_appears_after_update():
    """PA-UPD-AP-001 — a new service created in Admin appears on POS only after Update."""
    pass


@pytest.mark.skip(reason="PA-UPD-AP-002: same Admin-mutation gap as PA-UPD-AP-001.")
def test_price_change_reflects_after_update():
    """PA-UPD-AP-002 — a price change in Admin reflects on POS after Update content."""
    pass


@pytest.mark.skip(reason="PA-UPD-AP-003: same Admin-mutation gap as PA-UPD-AP-001.")
def test_deactivated_service_disappears_after_update():
    """PA-UPD-AP-003 — a service deactivated in Admin disappears after Update content."""
    pass


@pytest.mark.skip(reason="PA-UPD-AP-004: same Admin-mutation gap as PA-UPD-AP-001.")
def test_unassigned_service_disappears_after_update():
    """PA-UPD-AP-004 — a service unassigned from the site disappears after Update content."""
    pass


@pytest.mark.skip(reason="PA-UPD-AP-005: same Admin-mutation gap as PA-UPD-AP-001.")
def test_pos_service_settings_change_reflects_after_update():
    """PA-UPD-AP-005 — Hot Sale/order/colour change in Admin reflects after Update content."""
    pass


@pytest.mark.skip(reason="PA-UPD-RS-001: same Admin-mutation gap as PA-UPD-AP-001.")
def test_refresh_alone_pulls_latest_admin_changes():
    """PA-UPD-RS-001 — after a location is selected, a browser refresh alone pulls changes."""
    pass


@pytest.mark.skip(reason="PA-UPD-RS-002: same Admin-mutation gap as PA-UPD-AP-001.")
def test_pos_service_settings_change_reflects_after_refresh():
    """PA-UPD-RS-002 — Hot Sale/order/colour change in Admin reflects after a refresh."""
    pass


@allure.story("Refresh Sync")
@allure.title("PA-UPD-RS-003 Before any location is selected, refresh does not load services")
@pytest.mark.regression
def test_refresh_without_config_loads_no_services(pos_home, browser):
    browser.refresh()
    pos_home.wait_for_loaded()
    assert pos_home.get_product_tiles() == []

    browser.get("https://devpos.nxtwash.com/settings")
    settings_page = PosSettingsPage(browser)
    settings_page.wait_for_loaded()
    assert settings_page.tile_is_disabled("Update content / settings")


@pytest.mark.skip(
    reason="PA-UPD-RS-004: same Admin-mutation gap as PA-UPD-AP-001, plus a ~60s no-"
           "polling wait — revisit together."
)
def test_no_background_polling_without_update_or_refresh():
    """PA-UPD-RS-004 — without Update content or refresh, Admin changes aren't reflected."""
    pass


@pytest.mark.skip(
    reason="PA-UPD-RS-005: Automation=No per sheet — open question on whether refresh "
           "also moves the 'Last update' timestamp on Settings."
)
def test_refresh_updates_last_update_timestamp():
    """PA-UPD-RS-005 — does a refresh also update the 'Last update' timestamp?"""
    pass


@allure.story("Persistence")
@allure.title("PA-UPD-PER-001 Last update timestamp persists after reload")
@pytest.mark.regression
def test_last_update_persists_after_reload(pos_settings_configured, browser):
    pos_settings_configured.click_update_content()
    before = pos_settings_configured.get_last_update_text()

    browser.refresh()
    pos_settings_configured.wait_for_loaded()
    after = pos_settings_configured.get_last_update_text()
    assert after == before, "Last update text changed on a plain reload: %r -> %r" % (before, after)
