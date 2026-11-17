import re
import time

import allure
import pytest
from selenium.webdriver.common.by import By

from pages.pos_app.pos_settings_page import PosSettingsPage

pytestmark = [
    allure.epic("POS App"),
    allure.feature("Settings Screen"),
]

_ALL_TILES = PosSettingsPage.ALL_TILE_TITLES
_NON_DESTRUCTIVE_GATED_TILES = [
    t for t in _ALL_TILES
    if t not in PosSettingsPage.DESTRUCTIVE_TILE_TITLES
    and t not in ("POS Configuration Settings", "Update content / settings", "Cancel wash")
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


# ── Page Load ────────────────────────────────────────────────────────────────

@allure.story("Page Load")
@allure.title("PA-SET-PL-001 Settings loads with title, back arrow and version")
@pytest.mark.smoke
def test_settings_loads_with_title_and_version(pos_settings):
    assert pos_settings.get_page_title() == "Settings"
    assert pos_settings.get_version_text().startswith("Version:")


@allure.story("Page Load")
@allure.title("PA-SET-PL-002 Settings shows all 12 expected tiles")
@pytest.mark.smoke
def test_settings_shows_all_12_tiles(pos_settings):
    titles = pos_settings.get_tile_titles()
    assert len(titles) == 12, "Expected 12 tiles, got %d: %s" % (len(titles), titles)
    for expected in _ALL_TILES:
        assert expected in titles, "Expected tile %r, got: %s" % (expected, titles)


# ── Tile State ───────────────────────────────────────────────────────────────

@allure.story("Tile State")
@allure.title("PA-SET-TS-001 Before configuration, only POS Configuration Settings is enabled")
@pytest.mark.smoke
def test_only_config_tile_enabled_before_config(pos_settings):
    assert not pos_settings.tile_is_disabled("POS Configuration Settings")
    for title in _ALL_TILES:
        if title == "POS Configuration Settings":
            continue
        assert pos_settings.tile_is_disabled(title), "%r should be disabled pre-config" % title


@allure.story("Tile State")
@allure.title("PA-SET-TS-002 After configuration, the config tile shows the selected name")
@pytest.mark.smoke
def test_config_tile_shows_selected_name_after_config(pos_settings_configured):
    assert pos_settings_configured.get_tile_subtitle("POS Configuration Settings") == "VK wash 2"


@allure.story("Tile State")
@allure.title("PA-SET-TS-003 After configuration, all other tiles become enabled")
@pytest.mark.smoke
def test_all_tiles_enabled_after_config(pos_settings_configured):
    for title in _ALL_TILES:
        if title == "Cancel wash":
            continue  # stays disabled with no active wash — its own TC (TS-004)
        assert not pos_settings_configured.tile_is_disabled(title), (
            "%r should be enabled after configuration" % title
        )


@allure.story("Tile State")
@allure.title("PA-SET-TS-004 Cancel wash stays disabled with 'No active wash'")
@pytest.mark.regression
def test_cancel_wash_stays_disabled_with_no_active_wash(pos_settings_configured):
    assert pos_settings_configured.tile_is_disabled("Cancel wash")
    assert pos_settings_configured.get_tile_subtitle("Cancel wash") == "No active wash"


@allure.story("Tile Subtitles")
@allure.title("PA-SET-TS-005 Update content tile shows 'Last update: MM/DD/YYYY | h:mm AM/PM'")
@pytest.mark.regression
def test_update_content_subtitle_format(pos_settings_configured):
    subtitle = pos_settings_configured.get_tile_subtitle("Update content / settings")
    assert re.match(r"Last update: \d{1,2}/\d{1,2}/\d{4} \| \d{1,2}:\d{2} (AM|PM)", subtitle), (
        "Unexpected subtitle format: %r" % subtitle
    )


@allure.story("Tile Subtitles")
@allure.title("PA-SET-TS-006 Remove latest detected car shows 'License plate: No car'")
@pytest.mark.regression
def test_remove_car_subtitle_no_car(pos_settings_configured):
    assert pos_settings_configured.get_tile_subtitle("Remove latest detected car") == "License plate: No car"


@allure.story("Tile Subtitles")
@allure.title("PA-SET-TS-007 Test hardware subtitle lists 'Barcode scanner, credit card reader'")
@pytest.mark.extended
def test_test_hardware_subtitle(pos_settings_configured):
    assert pos_settings_configured.get_tile_subtitle("Test hardware") == "Barcode scanner, credit card reader"


# ── Navigation ───────────────────────────────────────────────────────────────

@allure.story("Navigation")
@allure.title("PA-SET-NAV-001 Back arrow returns to the previous screen (home)")
@pytest.mark.regression
def test_back_arrow_returns_to_home(pos_settings, browser):
    pos_settings.go_back()
    assert browser.current_url.rstrip("/") == "https://devpos.nxtwash.com"


@allure.story("Navigation")
@allure.title("PA-SET-NAV-002 Each enabled, non-destructive tile opens without a lingering error")
@pytest.mark.regression
@pytest.mark.parametrize("title", _NON_DESTRUCTIVE_GATED_TILES)
def test_non_destructive_tile_opens_without_error(pos_settings_configured, browser, title):
    before_url = browser.current_url
    pos_settings_configured.click_tile(title)
    time.sleep(1.5)

    assert pos_settings_configured.get_visible_error() is None, (
        "Opening %r surfaced an error" % title
    )

    # Close whatever opened: a modal's own close/X, Escape, or navigate back.
    dialogs = browser.find_elements(By.CSS_SELECTOR, "[role='dialog'], .modal.show")
    if dialogs:
        closers = browser.find_elements(
            By.CSS_SELECTOR,
            "[role='dialog'] button.add-customer-pm_close-button, "
            "[role='dialog'] [aria-label*='lose'], "
            ".modal.show button.add-customer-pm_close-button"
        )
        if closers:
            browser.execute_script("arguments[0].click();", closers[0])
        else:
            from selenium.webdriver.common.keys import Keys
            browser.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
    elif browser.current_url != before_url:
        browser.back()
    time.sleep(0.5)


@pytest.mark.skip(
    reason="PA-SET-DT-001: Automation=No per sheet. Confirmed live on 2026-11-17 that "
           "'Delete the last transaction' has NO confirmation gate at all — it executes "
           "instantly with a success toast on a single click. Flagging as a product gap "
           "rather than scripting a false-positive 'confirmation shown' assertion; never "
           "click this tile from automation (see PosSettingsPage.DESTRUCTIVE_TILE_TITLES)."
)
def test_delete_last_transaction_requires_confirmation():
    """PA-SET-DT-001 — Delete the last transaction asks for confirmation before deleting."""
    pass


@pytest.mark.skip(
    reason="PA-SET-DT-002: Automation=No per sheet. Confirmed live on 2026-11-17 that "
           "'Clear queue' showed no confirmation dialog either (queue was empty, so the "
           "destructive effect itself couldn't be observed, but no gate appeared before "
           "the click took effect). Never click this tile from automation."
)
def test_clear_queue_requires_confirmation():
    """PA-SET-DT-002 — Clear queue asks for confirmation before clearing."""
    pass


@pytest.mark.skip(
    reason="PA-SET-PER-001: Automation=No per sheet, 'Not Scheduled (Deferred)' — depends "
           "on UserRoles permission enforcement E2E, not yet built for the POS app."
)
def test_user_without_pos_settings_permission_is_blocked():
    """PA-SET-PER-001 — a user without POS settings permission can't access Settings."""
    pass


@pytest.mark.skip(
    reason="PA-SET-TDD-001: Automation=No per sheet, 'Not Scheduled (Future)' — each of "
           "Test hardware/Main settings/Receipt Configuration/Tunnel Screen Configuration/"
           "Select camera/CompWash/Remove car/Cancel wash needs its own dedicated sheet; "
           "out of scope for this pass."
)
def test_tile_deep_dive():
    """PA-SET-TDD-001 — deep-dive coverage for each individual settings tile."""
    pass
