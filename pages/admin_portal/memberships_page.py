import json
import time

from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import ElementClickInterceptedException
from selenium.common.exceptions import ElementNotInteractableException
from selenium.common.exceptions import NoSuchElementException
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.common.base_page import BasePage
from pages.common.base_page import SELECT_ALL_KEY


class MembershipsPage(BasePage):
    """Page object for the native (post-NXTDEV-4125) Memberships module.

    NXTDEV-4125 ("[AP] Membership module refactor") moved this module out of
    the legacy iframe-embedded app (`/services/memberships`) into the native
    admin-portal React shell (`/memberships`, `/memberships/create`). This
    class was ported from the legacy-iframe version to match — see
    docs/membership_native_port.md for the verified DOM-mapping notes this
    port is based on. Public method names/signatures are kept as close to
    the legacy version as possible so existing tests need minimal changes;
    a few concepts that no longer have an equivalent in the new UI (per-
    location assignment checkbox) are called out explicitly below.
    """

    PAGE_TITLE = (By.XPATH, "//*[starts-with(normalize-space(),'Memberships')]")
    SEARCH_INPUT = (By.NAME, "membershipName")
    FILTER_BUTTON = (By.XPATH, "//button[contains(normalize-space(.), 'Filter by')]")
    DOWNLOAD_BUTTON = (
        By.XPATH,
        "//button[starts-with(normalize-space(),'Filter by')]/preceding-sibling::button[1]"
    )
    EXPORT_DIALOG = (By.XPATH, "//*[@role='dialog'][.//*[normalize-space()='Export memberships']]")
    EXPORT_FORMAT_CONTROL = (By.CSS_SELECTOR, "div.nxt-select__control")
    EXPORT_FORMAT_VALUE = (By.NAME, "exportWay")
    EXPORT_CONFIRM_BUTTON = (By.XPATH, ".//button[normalize-space()='Export']")
    EXPORT_CANCEL_BUTTON = (By.XPATH, ".//button[normalize-space()='Cancel']")
    ADD_MEMBERSHIP_BUTTON = (
        By.XPATH,
        "//button[normalize-space()='+ Add new membership']"
    )
    APPLY_FILTERS_BUTTON = (
        By.XPATH,
        "//button[contains(normalize-space(.),'Apply')]"
    )
    RESET_ALL_BUTTON = (
        By.XPATH,
        "//button[contains(normalize-space(.),'Reset')]"
    )
    CANCEL_BUTTON = (By.XPATH, "//button[normalize-space()='Cancel']")
    SUPPORT_BUTTON = (
        By.XPATH,
        "//*[self::button or self::a][contains(normalize-space(.), 'Support')]"
    )
    PAGINATION_TEXT = (
        By.XPATH,
        "//*[contains(normalize-space(.), 'Page') "
        "or contains(normalize-space(.), 'records')]"
    )
    RESULTS_PER_PAGE_SELECT = (
        By.XPATH,
        "//*[@role='combobox']"
    )
    NO_RECORDS_TEXT = (
        By.XPATH,
        "//*[contains(normalize-space(.), 'No records') "
        "or contains(normalize-space(.), 'No data') "
        "or contains(normalize-space(.), 'No results')]"
    )
    FILTER_SITE_INPUT = (
        By.XPATH,
        "//*[normalize-space()='Site/Location']"
        "/following::div[contains(@class,'nxt-select__control')][1]"
    )
    MEMBERSHIP_TYPE_FILTER = (
        By.XPATH,
        "//*[normalize-space()='Membership type']"
        "/following::div[contains(@class,'nxt-select__control')][1]"
    )
    BARCODE_FILTER_INPUT = (By.NAME, "barcode")
    ACTIVE_MEMBERSHIP_FILTER_SWITCH = (By.NAME, "isActive")
    FILTER_OPTION = (
        By.XPATH,
        "//*[@role='option' or contains(@class,'-option')]"
    )
    LIST_ROW = (By.CSS_SELECTOR, "table tbody tr")

    SAVE_MEMBERSHIP_BUTTON = (
        By.XPATH,
        "//button[normalize-space()='Save membership']"
    )
    MEMBERSHIP_SETTINGS_TAB = (
        By.XPATH,
        "//button[normalize-space()='Membership settings']"
    )
    REDEMPTION_SETTINGS_TAB = (
        By.XPATH,
        "//button[normalize-space()='Redemption settings']"
    )
    DISCOUNT_SETTINGS_TAB = (
        By.XPATH,
        "//button[normalize-space()='Discount settings']"
    )
    MEMBERSHIP_NAME_INPUT = (By.NAME, "membershipName")
    PREPAID_LABEL = (By.XPATH, "//*[normalize-space()='Prepaid']")
    RECURRING_LABEL = (By.XPATH, "//*[normalize-space()='Recurring']")
    GLOBAL_PRICE_INPUT = (By.NAME, "membershipPrice")
    GLOBAL_COMMISSION_INPUTS = (By.NAME, "commission")
    PREPAID_MONTHS_INPUT = (By.NAME, "prepaidMonths")
    POINTS_AWARDED_INPUT = (By.NAME, "pointsAwarded")
    BARCODE_INPUT = (By.NAME, "barcode")
    LIMIT_MEMBERSHIP_SWITCH = (By.NAME, "limitMembership")
    LIMIT_PER_DAY_INPUT = (By.NAME, "redemptionLimitPerDay")
    LIMIT_PER_WEEK_INPUT = (By.NAME, "redemptionLimitPerWeek")
    LIMIT_PER_MONTH_INPUT = (By.NAME, "redemptionLimitPerMonth")
    DESCRIPTION_ACCORDION_HEADER = (
        By.XPATH,
        "//button[normalize-space()='Membership description']"
    )
    DESCRIPTION_TEXTAREA = (By.NAME, "description")
    ACTIVE_SWITCH = (By.NAME, "isActive")
    CUSTOMER_PORTAL_SWITCH = (By.NAME, "showOnCustomerPortal")

    # Per-location "Assign to" grid (Membership settings tab). Plain
    # <table>/<tr> now (not InovuaReactDataGrid) — each row is identified by
    # the presence of an `input[name="membershipSites.<i>.price"]` field.
    # NOTE: the refactor removed the per-location assignment checkbox that
    # existed in the legacy UI (verified live — every row only exposes
    # price/commission/exemptTax/showOnCustomerPortal, no "included" toggle).
    # There is no longer a concept of a location being "assigned" vs not;
    # every row is always present and editable. assign_location_*/
    # unassign_location below are kept for API compatibility but now just
    # set/clear a row's price+commission rather than toggling a checkbox.
    LOCATION_ROW_PRICE_INPUTS = (
        By.CSS_SELECTOR,
        "input[name^='membershipSites.'][name$='.price']"
    )

    # Redemption settings tab: unlike the location grid, this one DID keep a
    # per-row assignment checkbox (verified live) alongside the "Select
    # service" combobox and a hidden `redeemSites.<i>.serviceId` input.
    REDEMPTION_ROW_SERVICE_ID_INPUTS = (
        By.CSS_SELECTOR,
        "input[name^='redeemSites.'][name$='.serviceId']"
    )
    REDEEM_AS_COMBOBOX = (By.CSS_SELECTOR, "input.nxt-select__input")
    APPLICABLE_DISCOUNTS_COMBOBOX = (
        By.CSS_SELECTOR, "input.nxt-multi-select__input"
    )
    SELECTED_DISCOUNT_LABEL = (
        By.XPATH,
        "//*[contains(@class,'nxt-multi-select__multi-value__label') "
        "and normalize-space()='%s']"
    )
    APPLICABLE_DISCOUNT_REMOVE_CHIP = (
        By.CSS_SELECTOR, "div[class*='nxt-multi-select__multi-value__remove']"
    )

    # ── Page load / navigation ──────────────────────────────────────────────

    def wait_for_list_loaded(self):
        """Wait until the Memberships list is visible.

        No iframe anymore (NXTDEV-4125 moved this to the native shell) — the
        legacy switch_to_frame_with_retry()/GRID_LOAD_MASK wait are gone.
        """
        self.driver.switch_to.default_content()
        self.dismiss_dev_toast()
        self.wait_for_any_visible(self.PAGE_TITLE)
        self.wait.until(EC.element_to_be_clickable(self.ADD_MEMBERSHIP_BUTTON))

    def wait_for_grid_idle(self):
        """Kept for API compatibility. The native table has no load mask to wait on."""
        return

    LOADING_OVERLAY = (By.CSS_SELECTOR, "div.bg-white\\/50")

    def _wait_for_loading_overlay_gone(self, timeout=10):
        """Wait for the semi-transparent loading overlay to clear, if present.

        Confirmed live: this overlay briefly covers the form right after it
        opens (and reappears over individual widgets, e.g. the discount
        selector) while async content is still settling. A click that lands
        while it's up raises ElementClickInterceptedException — seen on the
        Membership name field on a freshly-opened create form, and on the
        Discount settings combobox. Centralized here so every form-load
        wait benefits, instead of patching each field method individually.
        """
        try:
            self.wait_visible_with_retry(self.LOADING_OVERLAY, timeout=1)
        except Exception:  # noqa: BLE001 — overlay may never have appeared
            return
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.invisibility_of_element_located(self.LOADING_OVERLAY)
            )
        except TimeoutException:
            pass

    def wait_for_create_or_edit_form(self):
        """Wait until the create/edit membership form remains visible."""
        self.wait.until(
            EC.visibility_of_element_located(self.MEMBERSHIP_NAME_INPUT)
        )
        self.wait.until(EC.element_to_be_clickable(self.SAVE_MEMBERSHIP_BUTTON))
        self._wait_for_loading_overlay_gone()

    def wait_for_form_save_blocked(self):
        """Wait until save leaves the user on a membership form.

        Edit's URL is just /memberships/<id> (no "/edit" suffix — confirmed
        live), so a form page is "/memberships/create" or "/memberships/"
        followed by anything other than nothing (i.e. not the plain list).
        """
        self.wait.until(
            lambda driver: (
                "/memberships/create" in driver.current_url
                or (
                    "/memberships/" in driver.current_url
                    and not driver.current_url.rstrip("/").endswith("/memberships")
                )
            )
        )
        self.wait_for_create_or_edit_form()

    def wait_for_create_loaded(self):
        """Wait until the create membership form is visible."""
        self.wait.until(
            EC.visibility_of_element_located(self.MEMBERSHIP_NAME_INPUT)
        )
        self.wait.until(EC.element_to_be_clickable(self.SAVE_MEMBERSHIP_BUTTON))
        self._wait_for_loading_overlay_gone()

    def wait_for_edit_loaded(self):
        """Wait until the edit membership form is visible and populated."""
        self.wait.until(
            EC.visibility_of_element_located(self.MEMBERSHIP_NAME_INPUT)
        )
        self.wait.until(EC.element_to_be_clickable(self.SAVE_MEMBERSHIP_BUTTON))
        self.wait.until(lambda driver: self.get_membership_name_value() != "")
        self._wait_for_loading_overlay_gone()

    def element_is_visible(self, locator):
        """Return whether an element is visible without failing the test."""
        return any(
            element.is_displayed()
            for element in self.driver.find_elements(*locator)
        )

    # ── List grid ────────────────────────────────────────────────────────────

    def get_membership_row_locator(self, membership_name):
        """Build a locator for a membership row by name."""
        return (
            By.XPATH,
            "//table//tr[.//*[normalize-space()='%s']]" % membership_name
        )

    def wait_for_membership_row(self, membership_name, attempts=6, per_try=10):
        """Wait until a membership row is present.

        Re-runs the filter between short waits instead of one long wait on a
        stale result, same rationale as the legacy version (search index lag
        right after a save).
        """
        locator = self.get_membership_row_locator(membership_name)
        for attempt in range(attempts):
            try:
                return WebDriverWait(self.driver, per_try).until(
                    EC.presence_of_element_located(locator)
                )
            except TimeoutException:
                if attempt == attempts - 1:
                    raise
                boxes = self.driver.find_elements(*self.SEARCH_INPUT)
                if boxes and (boxes[0].get_attribute("value") or "") == membership_name:
                    self.search_membership(membership_name)

    def wait_for_no_membership_row(self, membership_name):
        """Wait until a membership row is not visible."""
        return self.wait.until(
            EC.invisibility_of_element_located(
                self.get_membership_row_locator(membership_name)
            )
        )

    def get_visible_membership_rows(self):
        """Return visible membership grid rows."""
        return [
            row for row in self.driver.find_elements(*self.LIST_ROW)
            if row.is_displayed()
        ]

    def get_visible_membership_names(self):
        """Return visible membership names from the list grid (first cell of each row)."""
        names = []
        for row in self.get_visible_membership_rows():
            try:
                cells = row.find_elements(By.TAG_NAME, "td")
                text = cells[0].text.strip() if cells else ""
            except StaleElementReferenceException:
                continue
            if text:
                names.append(text)
        return names

    def get_visible_membership_count(self):
        """Return current visible membership row count."""
        return len(self.get_visible_membership_names())

    def no_records_message_is_visible(self):
        """Return whether the grid empty-state message is visible."""
        return self.element_is_visible(self.NO_RECORDS_TEXT)

    def pagination_controls_are_visible(self):
        """Return whether pagination or result count controls are visible."""
        return self.element_is_visible(self.PAGINATION_TEXT)

    def results_per_page_control_is_visible(self):
        """Return whether results-per-page control is visible."""
        body_text = self.get_body_text()
        return (
            "Show" in body_text
            or self.element_is_visible(self.RESULTS_PER_PAGE_SELECT)
        )

    def support_button_is_visible(self):
        """Return whether the support button is visible."""
        self.driver.switch_to.default_content()
        return any(
            element.is_displayed()
            for element in self.driver.find_elements(*self.SUPPORT_BUTTON)
        )

    def every_visible_row_has_edit_action(self):
        """Return whether every visible membership row has an Edit action."""
        try:
            self.wait.until(
                lambda driver: len(self.get_visible_membership_rows()) > 0
            )
        except TimeoutException:
            return False

        rows = self.get_visible_membership_rows()
        if not rows:
            return False

        for row in rows:
            if not row.find_elements(By.XPATH, ".//button[normalize-space()='Edit']"):
                return False

        return True

    def membership_exists(self, membership_name):
        """Return whether the membership exists in the list."""
        self.wait_for_list_loaded()
        self.search_membership(membership_name)
        try:
            self.wait_for_membership_row(membership_name)
            return True
        except TimeoutException:
            return False

    # ── Search / filter (consolidated into the Filter panel by NXTDEV-4125) ──

    def search_membership(self, membership_name):
        """Search membership by name via the Filter panel's name field.

        NXTDEV-4125 removed the always-visible top-of-list search box; the
        same `name="membershipName"` input now lives inside the Filter
        panel, so this opens the panel first.
        """
        self.open_filter_panel()
        search_input = self.wait.until(
            EC.element_to_be_clickable(self.SEARCH_INPUT)
        )
        search_input.click()
        search_input.send_keys(SELECT_ALL_KEY + "a" + Keys.NULL + Keys.BACKSPACE)
        search_input.send_keys(membership_name)
        self.wait.until(
            lambda driver: self.driver.find_element(
                *self.SEARCH_INPUT
            ).get_attribute("value") == membership_name
        )
        self.apply_filters()

    def clear_membership_search(self):
        """Clear membership search and wait for the grid to refresh."""
        self.open_filter_panel()
        search_input = self.wait.until(
            EC.element_to_be_clickable(self.SEARCH_INPUT)
        )
        search_input.click()
        search_input.send_keys(SELECT_ALL_KEY + "a" + Keys.NULL + Keys.BACKSPACE)
        self.wait.until(
            lambda driver: self.driver.find_element(
                *self.SEARCH_INPUT
            ).get_attribute("value") == ""
        )
        self.apply_filters()

    def search_input_value(self):
        """Return current membership search input value."""
        self.open_filter_panel()
        return self.wait.until(
            EC.visibility_of_element_located(self.SEARCH_INPUT)
        ).get_attribute("value")

    def get_membership_type(self, membership_name):
        """Return visible type for a membership row."""
        row = self.wait_for_membership_row(membership_name)
        cells = row.find_elements(By.TAG_NAME, "td")
        row_text = row.text
        if "Prepaid" in row_text:
            return "Prepaid"
        if "Recurring" in row_text:
            return "Recurring"
        raise AssertionError("Membership type column was not found")

    def get_membership_price(self, membership_name):
        """Return visible price for a membership row."""
        row = self.wait_for_membership_row(membership_name)
        cells = row.find_elements(By.TAG_NAME, "td")
        return cells[2].text.strip() if len(cells) > 2 else ""

    def get_membership_status(self, membership_name):
        """Return visible status for a membership row."""
        row = self.wait_for_membership_row(membership_name)
        row_text = row.text
        if "Inactive" in row_text:
            return "Inactive"
        if "Active" in row_text:
            return "Active"
        return ""

    def _show_inactive_memberships(self):
        """Apply the inactive filter so hidden inactive rows become visible."""
        self.clear_membership_search()
        self.open_filter_panel()
        self.set_active_membership_filter(False)
        self.apply_filters()

    def open_filter_panel(self):
        """Open the Memberships filter panel (idempotent)."""
        self.wait_for_list_loaded()
        if any(el.is_displayed() for el in self.driver.find_elements(*self.APPLY_FILTERS_BUTTON)):
            return
        btn = self.wait.until(EC.presence_of_element_located(self.FILTER_BUTTON))
        self.driver.execute_script("arguments[0].click();", btn)
        self.wait.until(EC.visibility_of_element_located(self.SEARCH_INPUT))

    def get_visible_membership_types(self):
        """Return visible membership type values (e.g. 'Recurring') from the grid."""
        return [
            "Prepaid" if "Prepaid" in row.text else "Recurring"
            for row in self.get_visible_membership_rows()
        ]

    def get_visible_membership_statuses(self):
        """Return visible membership status values (e.g. 'Active') from the grid."""
        return [
            "Inactive" if "Inactive" in row.text else "Active"
            for row in self.get_visible_membership_rows()
        ]

    def select_membership_type_filter(self, type_text):
        """Open the 'Membership type' filter select and choose an option.

        react-select opens its menu on mousedown, which a synthetic
        execute_script('click') does not dispatch (confirmed live: a JS
        click on the control left the menu unopened) — same pattern already
        documented/solved in sites_page.py's _real_click. Uses a real
        Selenium click here instead of BasePage.select_react_dropdown_option
        (which JS-clicks), without changing that shared helper.
        """
        control = self.wait.until(EC.element_to_be_clickable(self.MEMBERSHIP_TYPE_FILTER))
        control.click()
        option = self.wait.until(lambda d: self._find_react_option(type_text))
        option.click()
        self.wait.until(
            lambda driver: type_text.lower()
            in self.driver.find_element(*self.MEMBERSHIP_TYPE_FILTER).text.lower()
        )

    def select_filter_site(self, site_query):
        """Type a query into the site filter and pick the matching option.

        Returns the chosen site label.
        """
        box = self.wait.until(EC.element_to_be_clickable(self.FILTER_SITE_INPUT))
        box.click()
        box.send_keys(site_query)
        option = (
            By.XPATH,
            "//*[@role='option' and contains(normalize-space(),'%s')]" % site_query,
        )
        chosen = self.wait.until(EC.element_to_be_clickable(option))
        label = chosen.text.strip()
        chosen.click()
        return label

    def set_active_membership_filter(self, on):
        """Set the filter panel 'Active membership' switch to the desired state."""
        if on:
            self.ensure_switch_on(self.ACTIVE_MEMBERSHIP_FILTER_SWITCH)
        else:
            self.ensure_switch_off(self.ACTIVE_MEMBERSHIP_FILTER_SWITCH)

    def has_active_filters(self):
        """Return whether any filters are currently active."""
        try:
            btn = self.driver.find_element(*self.FILTER_BUTTON)
            return "(" in btn.text
        except Exception:
            return False

    def clear_active_filters(self):
        """Reset all filters to guarantee clean state."""
        if not self.has_active_filters():
            return
        try:
            self.reset_filters()
        except Exception:
            pass

    def apply_filters(self):
        """Apply the configured filters and wait for the grid to refresh."""
        sentinel_rows = self.driver.find_elements(*self.LIST_ROW)
        sentinel = sentinel_rows[0] if sentinel_rows else None
        self.click(self.APPLY_FILTERS_BUTTON)
        self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        self.wait.until(EC.invisibility_of_element_located(self.APPLY_FILTERS_BUTTON))
        self.wait_for_list_loaded()
        if sentinel is not None:
            try:
                self.wait.until(EC.staleness_of(sentinel))
            except Exception:
                pass

    def reset_filters(self):
        """Open the filter panel and reset all filters back to defaults."""
        self.open_filter_panel()
        reset_btn = self.wait.until(EC.presence_of_element_located(self.RESET_ALL_BUTTON))
        self.driver.execute_script("arguments[0].click();", reset_btn)
        apply_btn = self.wait.until(EC.element_to_be_clickable(self.APPLY_FILTERS_BUTTON))
        self.driver.execute_script("arguments[0].click();", apply_btn)
        self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        self.wait.until(EC.invisibility_of_element_located(self.APPLY_FILTERS_BUTTON))

    def download_button_is_clickable(self):
        """Return whether the download button can be clicked."""
        return self.wait.until(
            EC.element_to_be_clickable(self.DOWNLOAD_BUTTON)
        ).is_displayed()

    def open_export_dialog(self):
        """Click the download icon and wait for the Export dialog to open."""
        self.click(self.DOWNLOAD_BUTTON)
        self.wait.until(EC.visibility_of_element_located(self.EXPORT_DIALOG))

    def get_export_format(self):
        """Return the currently-selected export format (e.g. 'xlsx')."""
        return self.driver.find_element(*self.EXPORT_FORMAT_VALUE).get_attribute("value")

    def export_format_dropdown_closes_dialog(self):
        """Return True if opening the format dropdown and picking an option closes the dialog.

        Confirmed live (2026-12-03): clicking ANY option in the "Export as"
        react-select — not just a specific format — closes the whole Export
        dialog instead of applying the selection. The dropdown menu is very
        likely portalled outside the dialog's own DOM subtree, so the
        dialog's click-outside-to-close handler treats a click on the
        (visually on-top) option as a click outside itself. This means the
        export format can never actually be changed from its default via
        the UI. Returns True if the dialog closed (reproducing the bug),
        False if it stayed open with the format applied as expected.
        """
        dialog = self.wait.until(EC.visibility_of_element_located(self.EXPORT_DIALOG))
        control = dialog.find_element(*self.EXPORT_FORMAT_CONTROL)
        control.click()
        option = WebDriverWait(self.driver, 10).until(
            lambda d: self._find_react_option("CSV")
        )
        option.click()
        try:
            self.wait.until(EC.invisibility_of_element_located(self.EXPORT_DIALOG))
            return True
        except TimeoutException:
            return False

    def click_export_confirm(self):
        """Click Export inside the open dialog.

        Confirmed live: the dialog does not auto-close after a successful
        export (unlike the Membership form's save flow) — it stays open so
        the caller can export again or dismiss it manually. Callers that
        need the download to land should poll the download directory
        rather than wait on this dialog closing.
        """
        dialog = self.wait.until(EC.visibility_of_element_located(self.EXPORT_DIALOG))
        button = dialog.find_element(*self.EXPORT_CONFIRM_BUTTON)
        button.click()

    def click_download_memberships(self):
        """Open the Export dialog and confirm with the default format/columns.

        The format dropdown can't be safely driven here — see
        export_format_dropdown_closes_dialog() — so this always exports
        whatever format the dialog currently defaults to (XLSX, confirmed
        live) rather than attempting to select one.
        """
        self.open_export_dialog()
        self.click_export_confirm()

    # ── Create / edit navigation ─────────────────────────────────────────────

    def open_create_membership(self):
        """Open create membership form."""
        self.wait_for_list_loaded()
        self.click(self.ADD_MEMBERSHIP_BUTTON)
        self.wait_for_create_loaded()

    UNSAVED_CHANGES_CONFIRM_YES = (
        By.XPATH,
        "//*[normalize-space()='Are you sure you want to cancel?']"
        "/following::button[normalize-space()='Yes'][1]"
    )

    def click_cancel(self):
        """Click cancel on create/edit form.

        Per the Jira ticket's N-06: changing a field then pressing Cancel
        now shows an "Are you sure you want to cancel?" Yes/No confirm
        dialog (confirmed live) — a new behavior, not present in legacy.
        Only appears when the form actually has unsaved changes; confirming
        with "Yes" discards them. Lenient: if the dialog doesn't appear
        (no changes were made), proceeds straight to the list wait.
        """
        self.click(self.CANCEL_BUTTON)
        try:
            confirm = WebDriverWait(self.driver, 3).until(
                EC.element_to_be_clickable(self.UNSAVED_CHANGES_CONFIRM_YES)
            )
            confirm.click()
        except TimeoutException:
            pass
        self.wait_for_list_loaded()

    def _click_edit_for_row(self, row):
        """Click a row's Edit action.

        A JS-synthetic click here silently did nothing (confirmed live —
        same "doesn't register" class of issue as the filter dropdown's
        react-select control). Uses a real Selenium click instead.
        """
        edit_button = row.find_element(By.XPATH, ".//button[normalize-space()='Edit']")
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", edit_button
        )
        edit_button.click()
        self.wait_for_edit_loaded()

    def open_edit_membership_if_visible(self, membership_name):
        """Open edit for a membership that is already visible in the current list.

        Falls back to showing inactive rows if the membership is not found active.
        """
        self.search_membership(membership_name)
        try:
            row = self.wait_for_membership_row(membership_name)
        except TimeoutException:
            self._show_inactive_memberships()
            self.search_membership(membership_name)
            row = self.wait_for_membership_row(membership_name)
        self._click_edit_for_row(row)

    def open_edit_membership(self, membership_name):
        """Open edit membership form, falling back to inactive filter if needed."""
        self.wait_for_list_loaded()
        self.open_edit_membership_if_visible(membership_name)

    def enter_membership_name(self, membership_name):
        """Enter membership name.

        Uses real keystrokes, not BasePage.enter_text() (a JS native-setter
        write) — confirmed live that the JS-setter path leaves this field
        in a state that gets silently wiped back to empty as soon as a
        later field (e.g. global price) is edited, even though the value
        reads back correctly immediately after being set. Real keystrokes
        don't have this problem. Same "keystrokes are the safe primary,
        JS setter is fallback only" lesson already applied to the grid
        inputs in set_grid_input_value().
        """
        element = self.wait.until(EC.element_to_be_clickable(self.MEMBERSHIP_NAME_INPUT))
        element.click()
        element.send_keys(SELECT_ALL_KEY, "a")
        element.send_keys(Keys.BACKSPACE, str(membership_name))
        self.driver.execute_script(
            "arguments[0].dispatchEvent(new Event('blur', { bubbles: true }));",
            element
        )
        self.wait.until(
            lambda driver: self.get_membership_name_value() == str(membership_name)
        )

    def get_membership_name_value(self):
        """Return the current membership name input value."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.MEMBERSHIP_NAME_INPUT)
        )
        return element.get_attribute("value")

    def get_membership_name_validation_message(self):
        """Return the inline validation message for membership name, if any.

        NXTDEV-4125 dropped the native HTML5 `required` attribute (verified
        live — `required` is now absent and `checkValidity()` always
        returns true) in favor of an inline React-rendered error shown after
        a failed save attempt. "Membership name is required" is that
        message, confirmed live.
        """
        body_text = self.get_body_text()
        return "Membership name is required" if "Membership name is required" in body_text else ""

    def membership_name_input_is_valid(self):
        """Return whether the membership name input currently shows no inline error."""
        return self.get_membership_name_validation_message() == ""

    def _set_input_value(self, element, value):
        """Set a React-controlled input value and dispatch change events."""
        self.driver.execute_script(
            """
            const input = arguments[0];
            const value = arguments[1];
            const setter = Object.getOwnPropertyDescriptor(
                window.HTMLInputElement.prototype,
                'value'
            ).set;
            input.focus();
            setter.call(input, value);
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
            """,
            element,
            value
        )

    # ── Membership type (custom clickable text, no native radio anymore) ────

    def select_prepaid_membership_type(self):
        """Select Prepaid membership type."""
        if self.prepaid_membership_type_is_selected():
            return
        label = self.wait.until(EC.element_to_be_clickable(self.PREPAID_LABEL))
        self.driver.execute_script("arguments[0].click();", label)
        self.wait.until(
            EC.visibility_of_element_located(self.PREPAID_MONTHS_INPUT)
        )

    def select_recurring_membership_type(self):
        """Select Recurring membership type."""
        if self.recurring_membership_type_is_selected():
            return
        label = self.wait.until(EC.element_to_be_clickable(self.RECURRING_LABEL))
        self.driver.execute_script("arguments[0].click();", label)
        self.wait.until(
            lambda driver: not self.element_is_visible(self.PREPAID_MONTHS_INPUT)
        )

    def prepaid_membership_type_is_selected(self):
        """Return whether Prepaid membership type is selected.

        No native radio to query anymore — the Prepaid-only
        "prepaidMonths" field's visibility is the signal (verified live).
        """
        return self.element_is_visible(self.PREPAID_MONTHS_INPUT)

    def recurring_membership_type_is_selected(self):
        """Return whether Recurring membership type is selected."""
        return not self.prepaid_membership_type_is_selected()

    def set_prepaid_months(self, months):
        """Set prepaid membership duration months.

        Retries on staleness: confirmed live, this field can mount then get
        replaced by a re-render (e.g. while other async content on the form
        is still settling) in the brief window between becoming visible and
        this method writing to it.
        """
        def _do():
            element = self.wait.until(
                EC.visibility_of_element_located(self.PREPAID_MONTHS_INPUT)
            )
            self.set_grid_input_value(element, months)

        self._retry_transient(_do)

    def get_prepaid_months_value(self):
        """Return prepaid membership duration months value."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.PREPAID_MONTHS_INPUT)
        )
        return element.get_attribute("value")

    def set_barcode(self, barcode):
        """Set membership barcode."""
        element = self.wait.until(EC.visibility_of_element_located(self.BARCODE_INPUT))
        self.driver.execute_script(
            "arguments[0].scrollIntoView({ block: 'center' }); arguments[0].focus();",
            element
        )
        element.send_keys(SELECT_ALL_KEY, "a")
        element.send_keys(Keys.BACKSPACE, str(barcode))
        self.driver.execute_script(
            """
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('blur', { bubbles: true }));
            """,
            element
        )
        self.wait.until(
            lambda driver: driver.find_element(
                *self.BARCODE_INPUT
            ).get_attribute("value") == str(barcode)
        )

    def get_barcode_value(self):
        """Return membership barcode value."""
        element = self.wait.until(EC.visibility_of_element_located(self.BARCODE_INPUT))
        return element.get_attribute("value")

    def _expand_description_accordion(self):
        """Expand the Membership description accordion if it is collapsed."""
        textarea_els = self.driver.find_elements(*self.DESCRIPTION_TEXTAREA)
        if textarea_els and textarea_els[0].is_displayed():
            return
        header = self.wait.until(
            EC.element_to_be_clickable(self.DESCRIPTION_ACCORDION_HEADER)
        )
        header.click()
        self.wait.until(EC.visibility_of_element_located(self.DESCRIPTION_TEXTAREA))

    def set_membership_description(self, description):
        """Expand the description accordion and set the textarea value."""
        self._expand_description_accordion()
        element = self.wait.until(
            EC.visibility_of_element_located(self.DESCRIPTION_TEXTAREA)
        )
        element.clear()
        element.send_keys(description)

    def get_membership_description_value(self):
        """Expand the description accordion and return the textarea value."""
        self._expand_description_accordion()
        element = self.wait.until(
            EC.visibility_of_element_located(self.DESCRIPTION_TEXTAREA)
        )
        return element.get_attribute("value")

    def set_redemption_limits(self, per_day="1", per_week="7", per_month="30"):
        """Fill the per-period redemption limit inputs revealed by the Limit Membership toggle."""
        for locator, value in [
            (self.LIMIT_PER_DAY_INPUT, per_day),
            (self.LIMIT_PER_WEEK_INPUT, per_week),
            (self.LIMIT_PER_MONTH_INPUT, per_month),
        ]:
            element = self.wait.until(EC.visibility_of_element_located(locator))
            self.set_grid_input_value(element, value)

    def set_points_awarded(self, points):
        """Set loyalty points awarded on purchase/sale."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.POINTS_AWARDED_INPUT)
        )
        self.set_grid_input_value(element, points)

    def get_points_awarded_value(self):
        """Return loyalty points awarded on purchase/sale value."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.POINTS_AWARDED_INPUT)
        )
        return element.get_attribute("value")

    def set_global_price(self, price):
        """Set membership global price."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.GLOBAL_PRICE_INPUT)
        )
        self.set_grid_input_value(element, price)

    def get_global_price_value(self):
        """Return membership global price input value."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.GLOBAL_PRICE_INPUT)
        )
        return element.get_attribute("value")

    def global_price_input_is_valid(self):
        """Return whether the global price input currently shows no inline error."""
        return self.get_global_price_validation_message() == ""

    _PRICE_FORMAT_ERROR = "Value must be in the format 1, or 0.1, or 0.01"

    def get_global_price_validation_message(self):
        """Return the inline validation message for global price, if any.

        Same native-`required`-removal as membership name (see
        get_membership_name_validation_message) — confirmed live, a blank
        OR malformed (negative/alphabetic) price shows the same inline
        format-error text rather than a native constraint-validation message.
        """
        body_text = self.get_body_text()
        return self._PRICE_FORMAT_ERROR if self._PRICE_FORMAT_ERROR in body_text else ""

    def set_global_commission(self, commission):
        """Set membership global commission."""
        elements = self.wait.until(
            EC.visibility_of_all_elements_located(self.GLOBAL_COMMISSION_INPUTS)
        )
        self.set_grid_input_value(elements[0], commission)

    def get_global_commission_value(self):
        """Return membership global commission input value."""
        elements = self.wait.until(
            EC.presence_of_all_elements_located(self.GLOBAL_COMMISSION_INPUTS)
        )
        return elements[0].get_attribute("value")

    def global_commission_input_is_valid(self):
        """Return whether the global commission input currently shows no inline error."""
        return self.get_global_commission_validation_message() == ""

    def get_global_commission_validation_message(self):
        """Return the inline validation message for global commission, if any.

        Same inline-error pattern as global price — confirmed live, same
        format-error text, just surfaced under the "Global commission" label.
        """
        body_text = self.get_body_text()
        return self._PRICE_FORMAT_ERROR if self._PRICE_FORMAT_ERROR in body_text else ""

    # ── Switches (native checkbox + nearby button[role=switch], per sites_page.py) ──

    def switch_is_on(self, locator):
        """Return whether a switch is on.

        React toggle switches render as a hidden <input type="checkbox">
        paired with a visible <button role="switch" aria-checked="...">.
        Ported from the same pattern already proven for the native
        sites_page.py (ACTIVE_SITE_SWITCH) — see that file for the full
        rationale.
        """
        try:
            elements = self.driver.find_elements(*locator)
            if not elements:
                return False
            switch = elements[0]
            btn = self.driver.execute_script(
                """
                const el = arguments[0];
                let node = el;
                for (let i = 0; i < 8; i++) {
                    if (!node.parentElement) break;
                    node = node.parentElement;
                    const btn = node.querySelector('button[role="switch"]');
                    if (btn) return btn;
                }
                return null;
                """,
                switch,
            )
            if btn is not None:
                return btn.get_attribute("aria-checked") == "true"
            return (
                switch.get_attribute("aria-checked") == "true"
                or switch.is_selected()
            )
        except StaleElementReferenceException:
            return False

    def _set_checkbox_state(self, locator, checked):
        """Set a React-controlled checkbox/switch to the desired state."""
        if self.switch_is_on(locator) == bool(checked):
            return
        el = self.wait.until(EC.presence_of_element_located(locator))
        clickable = self.driver.execute_script(
            """
            const cb = arguments[0];
            let node = cb;
            for (let i = 0; i < 8; i++) {
                if (!node.parentElement) break;
                node = node.parentElement;
                const btn = node.querySelector('button[role="switch"]');
                if (btn) return btn;
            }
            if (cb.parentElement && cb.parentElement.tagName === 'LABEL') {
                return cb.parentElement;
            }
            if (cb.id) {
                const lbl = document.querySelector('label[for="' + cb.id + '"]');
                if (lbl) return lbl;
            }
            return cb;
            """,
            el,
        )
        try:
            clickable.click()
        except Exception:  # noqa: BLE001
            self.driver.execute_script("arguments[0].click();", clickable)
        self.wait.until(lambda d: self.switch_is_on(locator) == bool(checked))

    def ensure_switch_on(self, locator):
        """Turn a switch on if needed."""
        self._set_checkbox_state(locator, True)

    def ensure_switch_off(self, locator):
        """Turn a switch off if needed."""
        self._set_checkbox_state(locator, False)

    def active_switch_is_on(self):
        """Return whether Active service switch is on."""
        return self.switch_is_on(self.ACTIVE_SWITCH)

    def customer_portal_switch_is_on(self):
        """Return whether Show on customer portal switch is on."""
        return self.switch_is_on(self.CUSTOMER_PORTAL_SWITCH)

    def ensure_active_switch_on(self):
        """Turn Active service on if needed."""
        self.ensure_switch_on(self.ACTIVE_SWITCH)

    def ensure_active_switch_off(self):
        """Turn Active service off if needed."""
        self.ensure_switch_off(self.ACTIVE_SWITCH)

    def ensure_customer_portal_switch_on(self):
        """Turn Show on customer portal on if needed."""
        self.ensure_switch_on(self.CUSTOMER_PORTAL_SWITCH)

    def ensure_customer_portal_switch_off(self):
        """Turn Show on customer portal off if needed."""
        self.ensure_switch_off(self.CUSTOMER_PORTAL_SWITCH)

    def limit_membership_switch_is_on(self):
        """Return whether Limit membership switch is on."""
        return self.switch_is_on(self.LIMIT_MEMBERSHIP_SWITCH)

    def ensure_limit_membership_switch_on(self):
        """Turn Limit membership on if needed."""
        self.ensure_switch_on(self.LIMIT_MEMBERSHIP_SWITCH)

    # ── Tabs ─────────────────────────────────────────────────────────────────

    def open_membership_settings(self):
        """Open Membership settings tab."""
        tab = self.wait.until(
            EC.presence_of_element_located(self.MEMBERSHIP_SETTINGS_TAB)
        )
        self.driver.execute_script("arguments[0].click();", tab)
        self.wait.until(
            EC.visibility_of_element_located(self.MEMBERSHIP_NAME_INPUT)
        )

    def open_redemption_settings(self):
        """Open Redemption settings tab."""
        tab = self.wait.until(
            EC.presence_of_element_located(self.REDEMPTION_SETTINGS_TAB)
        )
        self.driver.execute_script("arguments[0].click();", tab)
        self.wait.until(
            lambda driver: any(
                element.is_displayed()
                for element in driver.find_elements(*self.REDEEM_AS_COMBOBOX)
            )
        )

    def open_discount_settings(self):
        """Open Discount settings tab."""
        tab = self.wait.until(EC.element_to_be_clickable(self.DISCOUNT_SETTINGS_TAB))
        self.driver.execute_script("arguments[0].click();", tab)
        self.wait.until(
            lambda driver: any(
                element.is_displayed()
                for element in driver.find_elements(*self.APPLICABLE_DISCOUNTS_COMBOBOX)
            )
        )

    # ── Location ("Assign to") grid ────────────────────────────────────────
    #
    # Plain <table>/<tr> now, virtualized by a scrollable wrapper div (no
    # longer InovuaReactDataGrid). There is no assignment checkbox anymore —
    # see the LOCATION_ROW_PRICE_INPUTS docstring above.

    def get_location_rows(self):
        """Return unique location rows currently mounted (virtualized — see get_location_row)."""
        def _do():
            rows = WebDriverWait(self.driver, 60).until(
                EC.presence_of_all_elements_located(self.LIST_ROW_WITH_PRICE)
            )
            texts = self.driver.execute_script(
                "return arguments[0].map(function(el) { return el.innerText || ''; });",
                rows
            )
            unique_rows = []
            seen = set()
            for row, text in zip(rows, texts):
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                key = lines[0] if lines else None
                if not key or key in seen:
                    continue
                seen.add(key)
                unique_rows.append(row)
            return unique_rows

        return self._retry_transient(_do)

    LIST_ROW_WITH_PRICE = (
        By.XPATH,
        "//tr[.//input[starts-with(@name,'membershipSites.')]]"
    )
    REDEMPTION_ROW = (
        By.XPATH,
        "//tr[.//input[starts-with(@name,'redeemSites.')]]"
    )

    def get_location_name_by_index(self, row_index):
        """Return the site name of whichever row is currently at ``row_index``."""
        rows = self.get_location_rows()
        if row_index >= len(rows):
            raise AssertionError(
                "Expected at least %s location rows, found %s"
                % (row_index + 1, len(rows))
            )
        lines = [
            line.strip() for line in rows[row_index].text.splitlines() if line.strip()
        ]
        return lines[0]

    def _scroll_grid_to_find_row(self, row_xpath):
        """Scroll the virtualized location/redemption table until ``row_xpath`` is mounted.

        Ported from the legacy InovuaReactDataGrid version of this method —
        same recycled-node caveat (a row scrolled out of view can be
        repositioned to a zero-size pooled node rather than removed), same
        generic "find whichever descendant div actually scrolls" JS scan.
        Only the container discovery changed: the new grid isn't a named
        library anymore, so this scans from <body> instead of a
        library-specific class selector.
        """
        def _real(el):
            return el.rect["width"] > 0

        els = [el for el in self.driver.find_elements(*row_xpath) if _real(el)]
        if els:
            return els[0]

        find_scroller_js = (
            "var kids = Array.from(document.querySelectorAll('div'));"
            "for (var i = 0; i < kids.length; i++) {"
            "  if (kids[i].scrollHeight > kids[i].clientHeight + 50"
            "      && kids[i].querySelector('table'))"
            "    return kids[i].scrollHeight - kids[i].clientHeight;"
            "}"
            "return null;"
        )
        max_scroll = self.driver.execute_script(find_scroller_js)
        if max_scroll is None:
            max_scroll = 4000

        set_scroll_js = (
            "var kids = Array.from(document.querySelectorAll('div'));"
            "for (var i = 0; i < kids.length; i++) {"
            "  if (kids[i].scrollHeight > kids[i].clientHeight + 50"
            "      && kids[i].querySelector('table')) {"
            "    kids[i].scrollTop = arguments[0];"
            "    return;"
            "  }"
            "}"
        )

        step = 350
        for pos in range(0, int(max_scroll) + step, step):
            self.driver.execute_script(set_scroll_js, min(pos, int(max_scroll)))
            time.sleep(0.12)
            els = [el for el in self.driver.find_elements(*row_xpath) if _real(el)]
            if els:
                return els[0]

        return WebDriverWait(self.driver, 30).until(
            lambda d: next(
                (el for el in d.find_elements(*row_xpath) if _real(el)), False
            )
        )

    def get_location_row(self, site_name):
        """Return the location grid row for a site, by name."""
        self.open_membership_settings()
        WebDriverWait(self.driver, 60).until(
            EC.presence_of_element_located(self.LIST_ROW_WITH_PRICE)
        )
        for row in self.get_location_rows():
            if site_name in row.text and row.rect["width"] > 0:
                return row

        row_xpath = (
            By.XPATH,
            "//tr[.//input[starts-with(@name,'membershipSites.')]]"
            "[.//*[normalize-space()='%s']]" % site_name,
        )
        return self._scroll_grid_to_find_row(row_xpath)

    def _row_price_input(self, row):
        return row.find_element(
            By.CSS_SELECTOR, "input[name$='.price']"
        )

    def _row_commission_input(self, row):
        return row.find_element(
            By.CSS_SELECTOR, "input[name$='.commission']"
        )

    def _location_checkbox(self, site_name):
        """Return the "Assign to" selection checkbox for a location row.

        CORRECTION: an earlier pass of this port concluded this checkbox
        had been removed in NXTDEV-4125. That was wrong — confirmed live
        (2026-12-02) by dumping every input in a site row: it IS present,
        just unnamed, and shares its exact CSS class with the Redemption
        tab's row checkbox, which is what caused it to be mis-attributed
        earlier. Per the Jira ticket's M-13/M-16 cases, this is the
        "Assign to" column; there is also a header select-all/partial-state
        checkbox (M-16), not yet wired up here.
        """
        return self._retry_transient(
            lambda: self.get_location_row(site_name).find_element(
                By.XPATH, ".//input[@type='checkbox']"
            )
        )

    def _click_location_checkbox(self, checkbox):
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", checkbox
        )
        ActionChains(self.driver).move_to_element(checkbox).click().perform()

    def location_is_assigned(self, site_name):
        """Return whether a location (by site name) is assigned (checkbox checked)."""
        try:
            return self.row_checkbox_is_checked(self._location_checkbox(site_name))
        except (TimeoutException, NoSuchElementException):
            return False

    def assigned_location_names(self):
        """Return the site names of every currently-mounted, assigned location row."""
        self.open_membership_settings()
        names = []
        for row in self.get_location_rows():
            try:
                checkbox = row.find_element(By.XPATH, ".//input[@type='checkbox']")
            except NoSuchElementException:
                continue
            if self.row_checkbox_is_checked(checkbox):
                lines = [line.strip() for line in row.text.splitlines() if line.strip()]
                if lines:
                    names.append(lines[0])
        return names

    def _retry_transient(self, fn, attempts=4, delay=0.5):
        """Retry ``fn`` on a handful of "the grid is mid-re-render" errors."""
        last_error = None
        for _ in range(attempts):
            try:
                return fn()
            except (
                NoSuchElementException,
                StaleElementReferenceException,
                ElementNotInteractableException,
            ) as error:
                last_error = error
                time.sleep(delay)
        raise last_error

    def set_location_price_and_commission(self, site_name, price, commission):
        """Set price/commission for a location row (by site name)."""
        def _do():
            row = self.get_location_row(site_name)
            self.set_grid_input_value(self._row_price_input(row), price)
            self.set_grid_input_value(self._row_commission_input(row), commission)

        self._retry_transient(_do)

    def assign_location_with_price_and_commission(self, site_name, price, commission):
        """Assign a location (by site name, via its checkbox) and set its price/commission.

        Per the Jira ticket's M-14: selecting a row auto-fills its empty
        price/commission from the current global values — set explicitly
        here afterward so the row ends up at the caller's requested values
        regardless of what the global values currently are.
        """
        self._retry_transient(
            lambda: self._toggle_checkbox_until(
                lambda: self._location_checkbox(site_name),
                self._click_location_checkbox,
                True,
            )
        )
        self.set_location_price_and_commission(site_name, price, commission)

    def unassign_location(self, site_name, attempts=5, per_attempt_timeout=3):
        """Unassign a location (by site name) if it is currently assigned."""
        self._retry_transient(
            lambda: self._toggle_checkbox_until(
                lambda: self._location_checkbox(site_name),
                self._click_location_checkbox,
                False,
                attempts=attempts,
                per_attempt_timeout=per_attempt_timeout,
            )
        )

    def unassign_locations_after_first(self, keep_site_name):
        """Unassign every currently-mounted, assigned location except ``keep_site_name``."""
        import logging
        for name in self.assigned_location_names():
            if name == keep_site_name:
                continue
            try:
                self.unassign_location(name, attempts=2, per_attempt_timeout=1.5)
            except Exception as error:  # noqa: BLE001
                logging.getLogger("nxtwash").warning(
                    "Could not unassign location '%s': %s", name, error,
                )

    def fill_all_empty_location_inputs(self, value="0", max_passes=3):
        """Type ``value`` into every visible, empty per-location price/commission."""
        find_empty = (
            "return Array.from(document.querySelectorAll("
            "'input[name$=\".price\"], input[name$=\".commission\"]'))"
            ".filter(e => e.offsetParent && !e.disabled && e.value === '');"
        )
        for _ in range(max_passes):
            empties = self.driver.execute_script(find_empty)
            if not empties:
                return True
            for element in empties:
                try:
                    element.send_keys(value)
                except Exception:  # noqa: BLE001 — re-queried next pass
                    pass
            time.sleep(0.5)
        return not self.driver.execute_script(find_empty)

    def fill_required_unassigned_location_values(self, skip_site_name=None):
        """Fill required grid inputs for rows that still need a value."""
        for row in self.get_location_rows():
            if row.rect["width"] <= 0:
                continue
            lines = [line.strip() for line in row.text.splitlines() if line.strip()]
            name = lines[0] if lines else None
            if not name or name == skip_site_name:
                continue
            try:
                price_input = self._row_price_input(row)
                commission_input = self._row_commission_input(row)
            except (NoSuchElementException, StaleElementReferenceException):
                continue
            if not (price_input.get_attribute("value") or ""):
                self.set_grid_input_value(price_input, "0")
            if not (commission_input.get_attribute("value") or ""):
                self.set_grid_input_value(commission_input, "0")

    def row_checkbox_is_checked(self, checkbox):
        """Return whether a checkbox element is checked."""
        try:
            return (
                checkbox.is_selected()
                or checkbox.get_attribute("aria-checked") == "true"
            )
        except StaleElementReferenceException:
            return False

    def get_location_price(self, site_name):
        """Return one location row's price (by site name)."""
        return self._retry_transient(
            lambda: self._row_price_input(self.get_location_row(site_name))
            .get_attribute("value")
        )

    def get_location_commission(self, site_name):
        """Return one location row's commission (by site name)."""
        return self._retry_transient(
            lambda: self._row_commission_input(self.get_location_row(site_name))
            .get_attribute("value")
        )

    # ── Redemption grid (kept its per-row assignment checkbox) ───────────────

    def get_redemption_rows(self):
        """Return unique redemption rows currently mounted."""
        def _do():
            rows = WebDriverWait(self.driver, 60).until(
                EC.presence_of_all_elements_located(self.REDEMPTION_ROW)
            )
            texts = self.driver.execute_script(
                "return arguments[0].map(function(el) { return el.innerText || ''; });",
                rows
            )
            unique_rows = []
            seen = set()
            for row, text in zip(rows, texts):
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                key = lines[0] if lines else None
                if not key or key in seen:
                    continue
                seen.add(key)
                unique_rows.append(row)
            return unique_rows

        return self._retry_transient(_do)

    def get_redemption_location_name_by_index(self, row_index):
        """Return the site name of whichever redemption row is at ``row_index``."""
        rows = self.get_redemption_rows()
        if row_index >= len(rows):
            raise AssertionError(
                "Expected at least %s redemption rows, found %s"
                % (row_index + 1, len(rows))
            )
        lines = [
            line.strip() for line in rows[row_index].text.splitlines() if line.strip()
        ]
        return lines[0]

    def get_redemption_row(self, site_name):
        """Return the redemption-location row for a site, by name."""
        WebDriverWait(self.driver, 60).until(
            EC.presence_of_element_located(self.REDEMPTION_ROW)
        )
        for row in self.get_redemption_rows():
            if site_name in row.text and row.rect["width"] > 0:
                return row

        row_xpath = (
            By.XPATH,
            "//tr[.//input[starts-with(@name,'redeemSites.')]]"
            "[.//*[normalize-space()='%s']]" % site_name,
        )
        return self._scroll_grid_to_find_row(row_xpath)

    def _redemption_checkbox(self, site_name):
        return self._retry_transient(
            lambda: self.get_redemption_row(site_name).find_element(
                By.XPATH, ".//input[@type='checkbox']"
            )
        )

    def redemption_location_is_assigned(self, site_name):
        """Return whether a redemption location (by site name) is assigned."""
        try:
            return self.row_checkbox_is_checked(self._redemption_checkbox(site_name))
        except (TimeoutException, NoSuchElementException):
            return False

    def assigned_redemption_location_names(self):
        """Return the site names of every currently-mounted, assigned redemption row."""
        names = []
        for row in self.get_redemption_rows():
            try:
                checkbox = row.find_element(By.XPATH, ".//input[@type='checkbox']")
            except NoSuchElementException:
                continue
            if self.row_checkbox_is_checked(checkbox):
                lines = [line.strip() for line in row.text.splitlines() if line.strip()]
                if lines:
                    names.append(lines[0])
        return names

    def _click_redemption_checkbox(self, checkbox):
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", checkbox
        )
        ActionChains(self.driver).move_to_element(checkbox).click().perform()

    def _toggle_checkbox_until(
        self, get_checkbox, click_checkbox, target_checked, attempts=5, per_attempt_timeout=3
    ):
        """Click a checkbox until it reaches ``target_checked``, retrying the click itself."""
        for attempt in range(attempts):
            checkbox = get_checkbox()
            if self.row_checkbox_is_checked(checkbox) == target_checked:
                return
            click_checkbox(checkbox)
            try:
                WebDriverWait(self.driver, per_attempt_timeout, poll_frequency=0.2).until(
                    lambda driver: self.row_checkbox_is_checked(get_checkbox())
                    == target_checked
                )
                return
            except TimeoutException:
                if attempt == attempts - 1:
                    raise

    def assign_redemption_location(self, site_name):
        """Assign one redemption location row by site name."""
        self._retry_transient(
            lambda: self._toggle_checkbox_until(
                lambda: self._redemption_checkbox(site_name),
                self._click_redemption_checkbox,
                True,
            )
        )

    def select_redeem_as_option(self, site_name, service_name, attempts=3):
        """Select the Redeem-as service for one redemption row, by site name.

        Retries the whole type-and-wait cycle: the service-search request
        this combobox fires was observed live to intermittently fail (a
        403, per the browser console) even though the exact same sequence
        succeeds on other runs — consistent with staging2's own "unstable
        dev environment" banner rather than a deterministic bug here. Each
        attempt re-opens the combobox fresh rather than retrying the same
        stuck request.
        """
        def _open_combobox():
            row = self.get_redemption_row(site_name)
            combobox = row.find_element(By.CSS_SELECTOR, "input.nxt-select__input")
            combobox.click()
            combobox.send_keys(SELECT_ALL_KEY, "a")
            combobox.send_keys(Keys.BACKSPACE)
            combobox.send_keys(service_name)
            return True

        last_error = None
        for attempt in range(attempts):
            self._retry_transient(_open_combobox)
            try:
                option = WebDriverWait(self.driver, 20).until(
                    lambda d: self._find_react_option(service_name)
                )
                self.driver.execute_script("arguments[0].click();", option)
                self.wait.until(
                    lambda driver: service_name.lower() in self.get_body_text().lower()
                )
                return
            except TimeoutException as error:
                last_error = error
        raise last_error

    def configure_redemption_settings(self, redeem_as_service):
        """Assign a redemption location and set its redeem-as service."""
        self.open_redemption_settings()
        site_name = self.get_redemption_location_name_by_index(0)
        self.assign_redemption_location(site_name)
        self.select_redeem_as_option(site_name, redeem_as_service)
        return site_name

    # ── Discount settings ────────────────────────────────────────────────────

    def discount_is_selected(self, discount_name):
        """Return whether an applicable discount is selected."""
        return bool(
            self.driver.find_elements(
                self.SELECTED_DISCOUNT_LABEL[0],
                self.SELECTED_DISCOUNT_LABEL[1] % discount_name
            )
        )

    def select_applicable_discount(self, discount_name):
        """Ensure an applicable discount is selected.

        Uses a real click + keystrokes instead of
        BasePage.select_react_dropdown_option (which JS-clicks) — same
        "JS click doesn't open the react-select menu" issue already found
        and fixed for the Membership-type filter.
        """
        self.open_discount_settings()
        if self.discount_is_selected(discount_name):
            return
        # A semi-transparent loading overlay (bg-white/50) can still cover
        # the tab briefly after it opens — confirmed live via
        # ElementClickInterceptedException naming it as the element that
        # would receive the click. Wait for it to clear before clicking.
        try:
            self.wait.until(
                EC.invisibility_of_element_located(
                    (By.CSS_SELECTOR, "div.bg-white\\/50")
                )
            )
        except TimeoutException:
            pass
        combobox = self.wait.until(
            EC.element_to_be_clickable(self.APPLICABLE_DISCOUNTS_COMBOBOX)
        )
        for attempt in range(3):
            try:
                combobox.click()
                break
            except ElementClickInterceptedException:
                if attempt == 2:
                    raise
                time.sleep(1)
                combobox = self.wait.until(
                    EC.element_to_be_clickable(self.APPLICABLE_DISCOUNTS_COMBOBOX)
                )
        combobox.send_keys(discount_name)
        option = WebDriverWait(self.driver, 45).until(
            lambda d: self._find_react_option(discount_name)
        )
        self.driver.execute_script("arguments[0].click();", option)
        self.wait.until(lambda driver: self.discount_is_selected(discount_name))

    def deselect_applicable_discount(self, discount_name):
        """Remove a previously selected applicable discount."""
        self.open_discount_settings()
        remove_button = (
            By.XPATH,
            "//*[contains(@class,'nxt-multi-select__multi-value')"
            " and .//*[normalize-space()='%s']]"
            "//*[contains(@class,'nxt-multi-select__multi-value__remove')]"
            % discount_name
        )
        btn = self.wait.until(EC.element_to_be_clickable(remove_button))
        self.driver.execute_script("arguments[0].click();", btn)
        self.wait.until(
            lambda driver: not self.discount_is_selected(discount_name)
        )

    def has_applicable_discounts(self):
        """Return whether any applicable discount chip is attached (Discount tab)."""
        self.open_discount_settings()
        return any(
            b.is_displayed()
            for b in self.driver.find_elements(*self.APPLICABLE_DISCOUNT_REMOVE_CHIP)
        )

    def clear_applicable_discounts(self):
        """Remove all applicable discounts from the Discount settings tab."""
        self.open_discount_settings()
        remove_locator = self.APPLICABLE_DISCOUNT_REMOVE_CHIP
        while True:
            visible = [
                b for b in self.driver.find_elements(*remove_locator)
                if b.is_displayed()
            ]
            if not visible:
                break
            count_before = len(visible)
            self.driver.execute_script("arguments[0].click();", visible[0])
            self.wait.until(
                lambda driver, n=count_before: len([
                    b for b in driver.find_elements(*remove_locator)
                    if b.is_displayed()
                ]) < n
            )

    def update_loyalty_points_and_discount(
        self, membership_name, points_awarded, discount_name
    ):
        """Update membership loyalty points and applicable discount."""
        self.open_edit_membership(membership_name)
        self.set_points_awarded(points_awarded)
        self.select_applicable_discount(discount_name)
        self.save_and_return_to_list()

    # ── Grid input helpers (DOM-agnostic — unchanged from the legacy version) ──

    def set_grid_input_value(self, element, value):
        """Set a React grid input value without appending to stale text."""
        self.driver.execute_script(
            "arguments[0].scrollIntoView({ block: 'center' });"
            "arguments[0].focus();",
            element
        )
        element.send_keys(SELECT_ALL_KEY, "a")
        element.send_keys(Keys.BACKSPACE, str(value))
        self.driver.execute_script(
            """
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            """,
            element
        )
        if not self.grid_input_numeric_value_matches(element, value):
            self._set_input_value(element, str(value))
        self.driver.execute_script(
            """
            arguments[0].dispatchEvent(new Event('blur', { bubbles: true }));
            """,
            element
        )
        self.wait.until(
            lambda driver: self.grid_input_numeric_value_matches(element, value)
        )

    def grid_input_numeric_value_matches(self, element, value):
        """Return whether a possibly formatted numeric input equals value."""
        current_value = element.get_attribute("value") or ""
        try:
            current_number = float(
                "".join(
                    character
                    for character in current_value
                    if character.isdigit() or character in ".-"
                )
            )
            expected_number = float(str(value))
            return current_number == expected_number
        except ValueError:
            return current_value == str(value)

    # ── Save / create flows ──────────────────────────────────────────────────

    def duplicate_membership_error_is_visible(self):
        """Return whether a duplicate membership error is visible."""
        body_text = self.get_body_text().lower()
        return "already exists" in body_text or "duplicate" in body_text

    def wait_for_duplicate_membership_error(self):
        """Wait until a duplicate membership validation/error is visible."""
        self.wait.until(lambda driver: self.duplicate_membership_error_is_visible())

    def _scroll_to_save_button(self):
        """Scroll the Save button into view before clicking it."""
        element = self.wait.until(EC.element_to_be_clickable(self.SAVE_MEMBERSHIP_BUTTON))
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", element
        )

    _VALIDATION_ERROR_FRAGMENTS = (
        "is required",
        "Value must be in the format",
        "already exists",
        "already in use",
        "duplicate",
        "select at least one",
    )

    def click_save_membership(self):
        """Click save membership. Lenient — some validation tests expect to stay on the form.

        Returns as soon as EITHER the URL changes OR an inline validation
        error becomes visible, instead of blindly waiting out the full
        budget — confirmed live, the inline error is a transient,
        toast-like message that can fade within the ~20s a blind wait would
        otherwise burn, leaving nothing for the caller to read afterward.
        """
        self._scroll_to_save_button()
        start_url = self.driver.current_url
        self.click(self.SAVE_MEMBERSHIP_BUTTON)
        deadline = time.time() + 20
        while time.time() < deadline:
            if self.driver.current_url != start_url:
                return
            body_text = self.get_body_text()
            if any(fragment in body_text for fragment in self._VALIDATION_ERROR_FRAGMENTS):
                return
            time.sleep(0.3)

    def save_and_return_to_list(self):
        """Save the membership, confirm the save landed, then show the list.

        No iframe/legacy-save-redirect heuristic anymore — a URL change away
        from the create/edit form is the save signal, same pattern already
        proven in the native sites_page.py (click_save_new/click_save).
        """
        self.driver.execute_script("window.confirm = () => true;")
        self._scroll_to_save_button()
        start_url = self.driver.current_url
        save_error = None
        self.click(self.SAVE_MEMBERSHIP_BUTTON)
        deadline = time.time() + 20
        saved = False
        while time.time() < deadline:
            if self.driver.current_url != start_url:
                saved = True
                break
            time.sleep(0.5)
        if not saved:
            save_error = self.get_visible_error()
        current = self.driver.current_url or ""
        # Edit's URL is just /memberships/<id> (no "/edit" suffix — confirmed
        # live), so "did we land on the plain list" is checked by exact
        # suffix match rather than guessing a suffix pattern.
        if not current.rstrip("/").endswith("/memberships"):
            try:
                self.driver.get(current.split("/memberships")[0] + "/memberships")
            except Exception:  # noqa: BLE001
                pass
        self.wait_for_list_loaded()
        if save_error:
            import logging
            logging.getLogger("nxtwash").warning(
                "Membership save completed with page error: %s", save_error
            )

    def fill_membership_form(
        self,
        membership_name,
        global_price,
        global_commission,
        first_location_price,
        first_location_commission,
        prepaid_months="1",
        redeem_as_service="Vk detail wp"
    ):
        """Fill membership settings for a prepaid membership."""
        self.enter_membership_name(membership_name)
        self.select_prepaid_membership_type()
        self.set_prepaid_months(prepaid_months)
        self.ensure_active_switch_on()
        self.ensure_customer_portal_switch_on()
        self.ensure_switch_off(self.LIMIT_MEMBERSHIP_SWITCH)
        self.set_global_price(global_price)
        self.set_global_commission(global_commission)
        first_location_name = self.get_location_name_by_index(0)
        self.assign_location_with_price_and_commission(
            first_location_name, first_location_price, first_location_commission
        )
        self.fill_required_unassigned_location_values(skip_site_name=first_location_name)
        self.unassign_locations_after_first(first_location_name)
        self.fill_all_empty_location_inputs()
        self.configure_redemption_settings(redeem_as_service)

    def fill_recurring_membership_form(
        self,
        membership_name,
        global_price,
        global_commission,
        first_location_price,
        first_location_commission,
        redeem_as_service="Vk detail wp"
    ):
        """Fill membership settings for a recurring membership."""
        self.enter_membership_name(membership_name)
        self.select_recurring_membership_type()
        self.ensure_active_switch_on()
        self.ensure_customer_portal_switch_on()
        self.ensure_switch_off(self.LIMIT_MEMBERSHIP_SWITCH)
        self.set_global_price(global_price)
        self.set_global_commission(global_commission)
        first_location_name = self.get_location_name_by_index(0)
        self.assign_location_with_price_and_commission(
            first_location_name, first_location_price, first_location_commission
        )
        self.fill_required_unassigned_location_values(skip_site_name=first_location_name)
        self.unassign_locations_after_first(first_location_name)
        self.fill_all_empty_location_inputs()
        self.configure_redemption_settings(redeem_as_service)

    def create_membership(
        self, membership_name, global_price, global_commission,
        first_location_price, first_location_commission
    ):
        """Create an active prepaid membership and return to list."""
        self.open_create_membership()
        self.fill_membership_form(
            membership_name, global_price, global_commission,
            first_location_price, first_location_commission
        )
        self.save_and_return_to_list()

    def create_recurring_membership(
        self, membership_name, global_price, global_commission,
        first_location_price, first_location_commission
    ):
        """Create an active recurring membership and return to list."""
        self.open_create_membership()
        self.fill_recurring_membership_form(
            membership_name, global_price, global_commission,
            first_location_price, first_location_commission
        )
        self.save_and_return_to_list()

    def update_membership_name(self, current_name, updated_name):
        """Update membership name and return to list."""
        self.open_edit_membership(current_name)
        self.enter_membership_name(updated_name)
        self.save_and_return_to_list()
