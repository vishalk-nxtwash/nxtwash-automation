import time

import allure
import pytest

from pages.pos_app.pos_settings_page import PosSettingsPage

pytestmark = [
    allure.epic("POS App"),
    allure.feature("Config Select"),
]

POS_CONFIG_NAME = "VK wash 2"
_EXPECTED_ACTIVE_CONFIGS = [
    "VK APOS05", "VK APOS06", "VK APOS05 EDIT", "VK APOS03 EDIT",
    "VK APOS03", "VK APOS02", "VK APOS1", "VK wash 2", "POS Outsidee1",
]


@pytest.fixture
def pos_settings(pos_home, browser):
    browser.get("https://devpos.nxtwash.com/settings")
    page = PosSettingsPage(browser)
    page.wait_for_loaded()
    return page


# ── Modal ────────────────────────────────────────────────────────────────────

@allure.story("Modal")
@allure.title("PA-CFG-MOD-001 Clicking POS Configuration Settings opens the select modal")
@pytest.mark.smoke
def test_config_tile_opens_modal(pos_settings):
    pos_settings.open_config_select_modal()
    assert pos_settings.get_modal_subtitle() == "Select the POS configuration"


@allure.story("Modal")
@allure.title("PA-CFG-MOD-002 Modal shows the label, dropdown and a disabled Accept")
@pytest.mark.smoke
def test_modal_shows_label_dropdown_and_disabled_accept(pos_settings):
    """[Resolved with product 2026-11-17] The POS app calls this record
    'Location'; the Admin portal calls the same record 'POS name' — same
    record, different label per app. By design."""
    pos_settings.open_config_select_modal()
    assert pos_settings.get_modal_label() == "Assign to POS configuration"
    assert pos_settings.get_select_placeholder() == "Select location"
    assert pos_settings.accept_is_disabled()


@allure.story("Modal")
@allure.title("PA-CFG-MOD-003 Background is not clickable while the modal is open")
@pytest.mark.extended
def test_background_not_clickable_while_modal_open(pos_settings, browser):
    pos_settings.open_config_select_modal()
    before_url = browser.current_url
    browser.execute_script("arguments[0].click();", browser.find_element("css selector", "body"))
    time.sleep(0.5)
    assert browser.current_url == before_url
    assert pos_settings.get_modal_subtitle() == "Select the POS configuration"


# ── Dropdown ─────────────────────────────────────────────────────────────────

@allure.story("Dropdown")
@allure.title("PA-CFG-DRO-001 Dropdown lists all active POS configs for the company")
@pytest.mark.smoke
def test_dropdown_lists_active_configs(pos_settings):
    pos_settings.open_config_select_modal()
    options = pos_settings.get_dropdown_options()
    for expected in _EXPECTED_ACTIVE_CONFIGS:
        assert expected in options, "Expected %r in dropdown, got: %s" % (expected, options)


@pytest.mark.skip(
    reason="PA-CFG-DRO-002: needs a confirmed, dedicated POS config in Admin that's safe "
           "to deactivate/reactivate for this check (Future Dependency: Admin POS settings) "
           "— no such managed fixture exists yet for this suite; toggling one of the real "
           "named configs (VK APOS05 etc.) risks breaking other POS test data."
)
def test_inactive_config_not_listed():
    """PA-CFG-DRO-002 — an inactive POS config in Admin is NOT listed."""
    pass


@pytest.mark.skip(
    reason="PA-CFG-DRO-003: P0 tenant-isolation check, but needs a confirmed POS config "
           "name belonging to a DIFFERENT company to assert its absence — no such cross-"
           "company config name is confirmed for this suite yet. Flagging as a real gap "
           "(P0) in docs/pos_app_test_coverage.md rather than scripting a weak proxy."
)
def test_other_company_config_not_listed():
    """PA-CFG-DRO-003 — a POS config belonging to another company is NOT listed."""
    pass


@pytest.mark.skip(
    reason="PA-CFG-DRO-004: Automation=No per sheet — documents whether a newly created "
           "Admin POS config needs an app reload to appear; no assertion specified."
)
def test_new_config_appears_without_reload():
    """PA-CFG-DRO-004 — a newly created POS config appears without an app reload."""
    pass


@allure.story("Dropdown")
@allure.title("PA-CFG-DRO-005 Dropdown supports type-to-filter")
@pytest.mark.extended
def test_dropdown_supports_type_to_filter(pos_settings):
    pos_settings.open_config_select_modal()
    filtered = pos_settings.get_dropdown_options(filter_text="VK wash 2")
    assert filtered == ["VK wash 2"], "Typing should filter to the exact match, got: %s" % filtered


# ── Accept ───────────────────────────────────────────────────────────────────

@allure.story("Accept")
@allure.title("PA-CFG-ACC-001 Accept stays disabled until a POS is selected")
@pytest.mark.smoke
def test_accept_disabled_until_selected(pos_settings):
    pos_settings.open_config_select_modal()
    assert pos_settings.accept_is_disabled()


@allure.story("Accept")
@allure.title("PA-CFG-ACC-002 Selecting 'VK wash 2' enables Accept")
@pytest.mark.smoke
def test_selecting_config_enables_accept(pos_settings):
    pos_settings.open_config_select_modal()
    pos_settings.select_pos_config(POS_CONFIG_NAME)
    assert not pos_settings.accept_is_disabled()


@allure.story("Accept")
@allure.title("PA-CFG-ACC-003 Accept closes the modal; tile subtitle shows the selected config")
@pytest.mark.smoke
def test_accept_closes_modal_and_updates_subtitle(pos_settings):
    pos_settings.open_config_select_modal()
    pos_settings.select_and_accept(POS_CONFIG_NAME)
    assert pos_settings.get_tile_subtitle("POS Configuration Settings") == POS_CONFIG_NAME
    assert not pos_settings.driver.find_elements(*pos_settings.MODAL) or \
        not pos_settings.driver.find_element(*pos_settings.MODAL).is_displayed()


@allure.story("Accept")
@allure.title("PA-CFG-ACC-004 Accept switches Scanning LP to Connected")
@pytest.mark.regression
def test_accept_connects_scanning_lp(pos_settings, browser):
    pos_settings.open_config_select_modal()
    pos_settings.select_and_accept(POS_CONFIG_NAME)

    from selenium.webdriver.support.ui import WebDriverWait
    WebDriverWait(browser, 20).until(
        lambda d: d.find_element("css selector", ".header-custom__vehicle-id-block_status").text
        == "Connected"
    )


@allure.story("Accept")
@allure.title("PA-CFG-ACC-005 Accept triggers an automatic content sync")
@pytest.mark.regression
def test_accept_triggers_automatic_sync(pos_settings):
    """[Resolved with product 2026-11-17] Selecting a location auto-syncs the
    POS to the latest content. Intended."""
    before = pos_settings.get_last_update_text()
    pos_settings.open_config_select_modal()
    pos_settings.select_and_accept(POS_CONFIG_NAME)
    after = pos_settings.get_last_update_text()
    assert after != before, "Last update timestamp should refresh automatically on Accept"


# ── Close ────────────────────────────────────────────────────────────────────

@allure.story("Close")
@allure.title("PA-CFG-CLO-001 X closes the modal without saving")
@pytest.mark.regression
def test_close_does_not_save_selection(pos_settings):
    before = pos_settings.get_tile_subtitle("POS Configuration Settings")
    pos_settings.open_config_select_modal()
    pos_settings.select_pos_config(POS_CONFIG_NAME)
    pos_settings.close_modal()
    after = pos_settings.get_tile_subtitle("POS Configuration Settings")
    assert after == before, "Closing via X should not persist the selection (was %r, now %r)" % (
        before, after
    )


# ── Persistence ──────────────────────────────────────────────────────────────

@allure.story("Persistence")
@allure.title("PA-CFG-PER-001 Selected config persists after a page reload")
@pytest.mark.regression
def test_config_persists_after_reload(pos_settings, browser):
    pos_settings.open_config_select_modal()
    pos_settings.select_and_accept(POS_CONFIG_NAME)

    browser.refresh()
    pos_settings.wait_for_loaded()
    assert pos_settings.get_tile_subtitle("POS Configuration Settings") == POS_CONFIG_NAME


# ── Change Config ────────────────────────────────────────────────────────────

@allure.story("Change Config")
@allure.title("PA-CFG-CC-001 Switching to another POS config updates the subtitle")
@pytest.mark.regression
def test_switching_config_updates_subtitle(pos_settings):
    pos_settings.open_config_select_modal()
    pos_settings.select_and_accept(POS_CONFIG_NAME)
    assert pos_settings.get_tile_subtitle("POS Configuration Settings") == POS_CONFIG_NAME

    pos_settings.open_config_select_modal()
    pos_settings.select_and_accept("VK APOS1")
    assert pos_settings.get_tile_subtitle("POS Configuration Settings") == "VK APOS1"


@pytest.mark.skip(
    reason="PA-CFG-CC-002: needs the register already opened, which depends on 'Open "
           "register' — itself not automatable yet per PA-CSM-MS-004/PA-CSM-REG-001 "
           "(Automation=No, pending its own Cash Report sheet)."
)
def test_switching_config_while_register_open_is_allowed():
    """PA-CFG-CC-002 — switching location while the register is open is allowed."""
    pass


@pytest.mark.skip(
    reason="PA-CFG-CC-003: needs a service added to an active ticket as precondition. "
           "The sale/ticket flow itself is marked Not Scheduled (Future) on the sheet "
           "(PA-CAT-TA-001) — deferring this until that flow has its own scripted, "
           "safe way to add-then-clear a ticket item."
)
def test_switching_config_with_active_ticket_is_allowed():
    """PA-CFG-CC-003 — switching location while a ticket is active is allowed."""
    pass


@pytest.mark.skip(
    reason="PA-CFG-CC-004: Automation=No per sheet (Edge) — open question on whether "
           "register/drawer/ticket state is kept or reset after switching location; "
           "no defined expected behaviour to assert yet."
)
def test_state_kept_after_switching_config_mid_shift():
    """PA-CFG-CC-004 — register status, drawer balance and ticket after switching."""
    pass


@pytest.mark.skip(
    reason="PA-CFG-NEG-001: Automation=No per sheet, 'Not Scheduled (Deferred)' — needs "
           "DevTools offline simulation during Accept."
)
def test_network_failure_during_accept_shows_error():
    """PA-CFG-NEG-001 — network failure during Accept shows an error, no half state."""
    pass
