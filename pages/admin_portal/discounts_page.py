import datetime
import re

from selenium.common.exceptions import NoSuchElementException
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.common.base_page import BasePage
from pages.common.base_page import SELECT_ALL_KEY


class DiscountsPage(BasePage):

    # Native list heading reads "Discounts (N)" — same element doubles as the
    # live filter-result count (no more separate panel-footer amount).
    PAGE_HEADING = (
        By.XPATH,
        "//div[contains(@class,'text-xl/5') and starts-with(normalize-space(),'Discounts (')]"
    )
    SEARCH_INPUT = (By.NAME, "discountName")
    FILTER_BUTTON = (
        By.XPATH,
        "//button[contains("
        "translate(normalize-space(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz')"
        ",'filter by')]"
    )
    DOWNLOAD_BUTTON = (
        By.XPATH,
        "//button[.//*[contains(@class,'lucide-download')]]"
    )
    ADD_DISCOUNT_BUTTON = (
        By.XPATH,
        "//button[normalize-space()='+ Add new discount']"
    )
    GRID_LOAD_MASK = (
        By.XPATH,
        "//*[contains(@class,'loading') or contains(@class,'spinner') or "
        "contains(@class,'skeleton')]"
    )
    SAVE_DISCOUNT_BUTTON = (
        By.XPATH,
        "//button[normalize-space()='Save discount']"
    )
    CANCEL_BUTTON = (
        By.XPATH,
        "//button[normalize-space()='Cancel']"
    )
    APPLY_FILTERS_BUTTON = (
        By.XPATH,
        "//button[normalize-space()='Apply filters']"
    )
    RESET_ALL_BUTTON = (By.XPATH, "//button[normalize-space()='Reset filters']")
    FILTER_SITE_INPUT = (
        By.XPATH,
        "//*[normalize-space()='Site/Location']/following::input[@role='combobox'][1]"
    )
    # Plain checkbox now (name="isActive"), not an Inovua role="switch" —
    # toggled via its wrapping <label>, same shape as the create/edit form's
    # Active discount switch.
    ACTIVE_FILTER_SWITCH = (By.NAME, "isActive")
    FILTER_OPTION = (
        By.XPATH,
        "//*[contains(@class,'select__option') and not(contains(@class,'No options'))]"
    )

    DISCOUNT_NAME_INPUT = (By.NAME, "discountName")
    SERVICE_CATEGORY_COMBOBOX = (
        By.XPATH,
        "//*[normalize-space()='Select service category']"
        "/following::input[@role='combobox'][1]"
    )
    BARCODE_INPUT = (By.NAME, "barcode")
    # Discount type is no longer a real <input type="radio"> — it's a
    # clickable div pair whose selected state only shows via a class swap
    # on the inner dot-span ('border-blue-500' selected, 'border-gray-300'
    # not). See _is_discount_type_selected().
    AMOUNT_TYPE_OPTION = (By.XPATH, "//*[normalize-space()='Amount ($)']")
    PERCENTAGE_TYPE_OPTION = (By.XPATH, "//*[normalize-space()='Percentage (%)']")
    DISCOUNT_AMOUNT_INPUT = (By.NAME, "discountValue")
    DATE_INPUTS = (
        By.XPATH,
        "//input[@placeholder='Select date range']"
    )
    TIME_INPUT = (By.XPATH, "//input[@type='time']")
    # Plain checkbox now (name="isActive"/"applyToAllSites"), not an Inovua
    # role="switch" — toggled via its wrapping <label>, same shape as the
    # list filter panel's Active discount switch.
    ACTIVE_SWITCH = (By.NAME, "isActive")
    ALL_LOCATIONS_SWITCH = (By.NAME, "applyToAllSites")
    LOCATION_ROWS = (By.XPATH, "//tbody/tr[.//input[@type='checkbox']]")
    SELECTED_CATEGORY = (
        By.XPATH,
        "//*[normalize-space()='Select service category']"
        "/following::*[contains(@class,'form-select__single-value')][1]"
    )

    def wait_for_list_loaded(self):
        """Wait until the Discounts list is visible."""
        self.driver.switch_to.default_content()
        self.dismiss_dev_toast()
        self.wait_visible_with_retry(self.PAGE_HEADING)
        self.wait_clickable_with_retry(self.ADD_DISCOUNT_BUTTON)
        self.wait_for_grid_idle()

    def wait_for_grid_idle(self):
        """Wait until the React grid load mask is not blocking interactions."""
        from selenium.webdriver.support.ui import WebDriverWait
        def _mask_gone(driver):
            for mask in driver.find_elements(*self.GRID_LOAD_MASK):
                try:
                    if mask.is_displayed():
                        return False
                except StaleElementReferenceException:
                    continue
            return True
        WebDriverWait(self.driver, 60).until(_mask_gone)

    def wait_for_create_loaded(self):
        """Wait until the create discount form is visible."""
        self.wait_visible_with_retry(self.DISCOUNT_NAME_INPUT)
        self.wait_clickable_with_retry(self.SAVE_DISCOUNT_BUTTON)

    def wait_for_edit_loaded(self):
        """Wait until the edit discount form is visible."""
        self.wait_visible_with_retry(self.DISCOUNT_NAME_INPUT)
        self.wait_clickable_with_retry(self.SAVE_DISCOUNT_BUTTON)
        WebDriverWait(self.driver, 30).until(
            lambda driver: self.get_discount_name_value() != ""
        )
        self.wait_for_grid_idle()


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

    def get_discount_row_locator(self, discount_name):
        """Build a locator for a discount row by name."""
        return (
            By.XPATH,
            "//tr[.//td[1]//div[normalize-space()='%s']]" % discount_name
        )

    def wait_for_discount_row(self, discount_name):
        """Wait until a discount row is visible."""
        return self.wait.until(
            EC.visibility_of_element_located(
                self.get_discount_row_locator(discount_name)
            )
        )

    def search_discount(self, discount_name):
        """Search discount by name via the Filter by panel."""
        self.open_filter_panel()
        search_input = self.wait.until(
            EC.element_to_be_clickable(self.SEARCH_INPUT)
        )
        search_input.click()
        search_input.send_keys(SELECT_ALL_KEY + "a" + Keys.NULL + Keys.BACKSPACE)
        search_input.send_keys(discount_name)
        self.wait.until(
            lambda driver: driver.find_element(
                *self.SEARCH_INPUT
            ).get_attribute("value") == discount_name
        )
        self.apply_filters()

    def clear_discount_search(self):
        """Clear the discount search box."""
        self.open_filter_panel()
        search_input = self.wait.until(
            EC.element_to_be_clickable(self.SEARCH_INPUT)
        )
        search_input.click()
        search_input.send_keys(SELECT_ALL_KEY + "a" + Keys.NULL + Keys.BACKSPACE)
        self.wait.until(
            lambda driver: driver.find_element(
                *self.SEARCH_INPUT
            ).get_attribute("value") == ""
        )
        self.apply_filters()

    def discount_exists(self, discount_name):
        """Return whether the discount exists in the list."""
        self.wait_for_list_loaded()
        self.search_discount(discount_name)

        try:
            self.wait_for_discount_row(discount_name)
            return True
        except TimeoutException:
            return False

    def get_discount_status(self, discount_name):
        """Return visible status for a discount row.

        The native Discounts grid (post iframe migration) has no Active/
        Inactive column — see the DS status xfail notes. Returns None until
        product confirms a replacement signal.
        """
        self.wait_for_discount_row(discount_name)
        return None

    def open_filter_panel(self):
        """Open the Discounts filter panel (idempotent — no-op if already open)."""
        self.wait_for_list_loaded()
        if any(el.is_displayed() for el in self.driver.find_elements(*self.APPLY_FILTERS_BUTTON)):
            return
        btn = self.wait.until(EC.element_to_be_clickable(self.FILTER_BUTTON))
        self.driver.execute_script("arguments[0].click();", btn)
        self.wait.until(EC.visibility_of_element_located(self.FILTER_SITE_INPUT))
        self.wait.until(EC.element_to_be_clickable(self.APPLY_FILTERS_BUTTON))

    def download_button_is_clickable(self):
        """Return whether the download button can be clicked."""
        return self.wait.until(
            EC.element_to_be_clickable(self.DOWNLOAD_BUTTON)
        ).is_displayed()

    def get_visible_discount_names(self):
        """Return visible discount names from the list grid."""
        cells = self.driver.find_elements(
            By.XPATH,
            "//table//tbody/tr/td[1]//div[normalize-space()]"
        )
        return [
            cell.text.strip()
            for cell in cells
            if cell.is_displayed() and cell.text.strip()
        ]

    def get_visible_discount_statuses(self):
        """Return visible discount status values (e.g. 'Active') from the grid.

        The native Discounts grid (post iframe migration) has no Active/
        Inactive column — see the DS status xfail notes. Returns an empty
        list until product confirms a replacement signal.
        """
        return []

    def set_active_discount_filter(self, on):
        """Set the filter panel 'Active discount' switch to the desired state."""
        checkbox = self.wait.until(
            EC.presence_of_element_located(self.ACTIVE_FILTER_SWITCH)
        )
        if checkbox.is_selected() != on:
            label = checkbox.find_element(By.XPATH, "./ancestor::label[1]")
            ActionChains(self.driver).move_to_element(label).click(label).perform()
            self.wait.until(
                lambda driver: driver.find_element(
                    *self.ACTIVE_FILTER_SWITCH
                ).is_selected() == on
            )

    def select_filter_site(self, site_name=None):
        """Pick a site in the filter panel (first option if name omitted).

        Returns the chosen site label, or None if no matching options appear.
        """
        from selenium.common.exceptions import TimeoutException as _TE
        box = self.wait.until(EC.element_to_be_clickable(self.FILTER_SITE_INPUT))
        self.driver.execute_script("arguments[0].click();", box)
        if site_name:
            box.send_keys(site_name)
            try:
                option = WebDriverWait(self.driver, 20).until(
                    lambda d: self._find_react_option(site_name)
                )
                label = option.text.strip()
                self.driver.execute_script("arguments[0].click();", option)
                return label
            except _TE:
                return None
        # No site_name given — click the first available option
        try:
            option = self.wait.until(EC.visibility_of_element_located(self.FILTER_OPTION))
            label = option.text.strip()
            self.driver.execute_script("arguments[0].click();", option)
            return label
        except _TE:
            return None

    def get_filter_result_count(self):
        """Return the live 'Discounts (N)' count from the page heading."""
        text = self.wait.until(
            EC.visibility_of_element_located(self.PAGE_HEADING)
        ).text
        match = re.search(r"\d+", text)
        return int(match.group()) if match else 0

    def apply_filters(self):
        """Apply the configured filters and wait for the grid to refresh.

        The filter panel stays open after Apply now (it no longer closes
        itself), so there is nothing to wait for it to disappear.
        """
        self.click(self.APPLY_FILTERS_BUTTON)
        self.wait_for_grid_idle()

    def reset_filters(self):
        """Open the filter panel and reset all filters back to defaults.

        Reset re-applies the cleared filters itself — no separate Apply
        click or panel-close needed.
        """
        self.open_filter_panel()
        self.click(self.RESET_ALL_BUTTON)
        self.wait_for_grid_idle()

    def reset_filters_if_active(self):
        try:
            body = self.get_body_text()
            if "Filter by (" in body:
                self.reset_filters()
        except Exception:
            pass

    def open_create_discount(self):
        """Open create discount form."""
        self.wait_for_list_loaded()
        self.click(self.ADD_DISCOUNT_BUTTON)
        self.wait_for_create_loaded()

    def open_edit_discount(self, discount_name):
        """Open edit discount form."""
        self.wait_for_list_loaded()
        self.search_discount(discount_name)

        for attempt in range(2):
            try:
                row = self.wait_for_discount_row(discount_name)
                edit_button = row.find_element(
                    By.XPATH,
                    ".//*[normalize-space()='Edit']/ancestor::button[1]"
                )
                self.driver.execute_script("arguments[0].click();", edit_button)
                break
            except StaleElementReferenceException:
                if attempt == 1:
                    raise
                self.search_discount(discount_name)

        self.wait_for_edit_loaded()

    def enter_discount_name(self, discount_name):
        """Enter discount name."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.DISCOUNT_NAME_INPUT)
        )
        element.click()
        element.send_keys(SELECT_ALL_KEY + "a" + Keys.NULL + Keys.BACKSPACE)
        element.send_keys(discount_name)
        # Accept truncated values (app may enforce maxlength).
        self.wait.until(
            lambda driver: (
                lambda v: bool(v) and discount_name.startswith(v)
            )(driver.find_element(*self.DISCOUNT_NAME_INPUT).get_attribute("value") or "")
        )

    def get_discount_name_value(self):
        """Return the current discount name input value."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.DISCOUNT_NAME_INPUT)
        )
        return element.get_attribute("value")

    def get_discount_name_validation_message(self):
        """Return native validation message for discount name input."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.DISCOUNT_NAME_INPUT)
        )
        return self.driver.execute_script(
            "return arguments[0].validationMessage;",
            element
        )

    def discount_name_input_is_valid(self):
        """Return native validity state for discount name input."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.DISCOUNT_NAME_INPUT)
        )
        return self.driver.execute_script(
            "return arguments[0].checkValidity();",
            element
        )

    def open_service_category_dropdown(self):
        """Click the service category combobox to open its dropdown."""
        combobox = self.wait.until(
            EC.element_to_be_clickable(self.SERVICE_CATEGORY_COMBOBOX)
        )
        combobox.click()

    def select_service_category(self, service_category, fallback=None):
        """Select discount service category from the React select."""
        self.open_service_category_dropdown()

        option = self.find_select_option(service_category)
        selected_label = service_category

        if option is None and fallback is not None:
            option = self.find_select_option(fallback)
            selected_label = fallback

        if option is None:
            raise AssertionError(
                "Service category option was not found: %s" % service_category
            )

        self.driver.execute_script("arguments[0].click();", option)
        self.wait.until(
            lambda driver: (
                (body := self.get_body_text()) is not None
                and selected_label.lower() in body.lower()
            )
        )

    def find_select_option(self, option_text):
        """Return a visible React Select option by case-insensitive text."""
        try:
            return self.wait.until(
                lambda d: self._find_react_option(option_text)
            )
        except Exception:
            return None

    def _is_discount_type_selected(self, locator):
        """Return whether a discount-type pseudo-radio option is selected.

        Not a real <input type="radio"> — selected state only shows as a
        class swap on the option's first child (the dot indicator):
        'border-blue-500' selected, 'border-gray-300' not.
        """
        try:
            option = self.driver.find_element(*locator)
            dot = option.find_element(By.XPATH, "./*[1]")
            return "border-blue-500" in dot.get_attribute("class")
        except StaleElementReferenceException:
            return False

    def select_amount_discount_type(self):
        """Select Amount discount type."""
        if not self._is_discount_type_selected(self.AMOUNT_TYPE_OPTION):
            option = self.wait.until(
                EC.element_to_be_clickable(self.AMOUNT_TYPE_OPTION)
            )
            option.click()
            self.wait.until(
                lambda driver: self._is_discount_type_selected(self.AMOUNT_TYPE_OPTION)
            )

    def amount_discount_type_is_selected(self):
        """Return whether Amount discount type is selected."""
        self.wait.until(EC.presence_of_element_located(self.AMOUNT_TYPE_OPTION))
        return self._is_discount_type_selected(self.AMOUNT_TYPE_OPTION)

    def set_discount_amount(self, amount):
        """Set discount amount."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.DISCOUNT_AMOUNT_INPUT)
        )
        element.click()
        element.send_keys(SELECT_ALL_KEY + "a" + Keys.NULL + Keys.BACKSPACE)
        element.send_keys(str(amount))
        self.wait.until(
            lambda driver: driver.find_element(
                *self.DISCOUNT_AMOUNT_INPUT
            ).get_attribute("value") == str(amount)
        )

    def get_discount_amount_value(self):
        """Return discount amount input value."""
        element = self.wait.until(
            EC.visibility_of_element_located(self.DISCOUNT_AMOUNT_INPUT)
        )
        return element.get_attribute("value")

    def set_location_discount_value_by_index(self, row_index, value):
        """Set one visible location row discount value."""
        rows = self.get_location_rows()

        if row_index >= len(rows):
            raise AssertionError(
                "Expected at least %s location rows, found %s"
                % (row_index + 1, len(rows))
            )

        # Per-row field names are indexed (discountSites.N.discountValue),
        # not a plain "discountValue" — match on the suffix instead of the
        # exact name so this works regardless of the row's real index.
        discount_input = rows[row_index].find_element(
            By.XPATH, ".//input[contains(@name,'.discountValue')]"
        )
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", discount_input
        )
        discount_input.send_keys(SELECT_ALL_KEY + "a" + Keys.NULL + Keys.BACKSPACE)
        discount_input.send_keys(str(value))
        self.wait.until(
            lambda driver: rows[row_index].find_element(
                By.XPATH, ".//input[contains(@name,'.discountValue')]"
            ).get_attribute("value") == str(value)
        )

    def select_location_discount_type_by_index(self, row_index, discount_type):
        """Select one visible location row discount type."""
        rows = self.get_location_rows()

        if row_index >= len(rows):
            raise AssertionError(
                "Expected at least %s location rows, found %s"
                % (row_index + 1, len(rows))
            )

        row = rows[row_index]
        # This control isn't searchable (only Amount/Percentage, no typed
        # filtering needed), so react-select renders its input as a
        # near-zero-size DummyInput — clicking it directly raises
        # ElementNotInteractableException. Click the value-container it
        # sits in instead, which is the real, properly-sized click target.
        value_container = row.find_element(
            By.XPATH, ".//div[contains(@class,'value-container')]"
        )
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", value_container
        )
        value_container.click()
        option = WebDriverWait(self.driver, 20).until(
            lambda d: self._find_react_option(discount_type)
        )
        self.driver.execute_script("arguments[0].click();", option)
        self.wait.until(
            lambda driver: discount_type.lower()
            in self.get_location_rows()[row_index].text.lower()
        )

    def get_location_rows(self):
        """Return unique visible location assignment rows."""
        rows = self.wait.until(
            EC.presence_of_all_elements_located(self.LOCATION_ROWS)
        )
        # One script call: the table lists every site (850+ on staging), and
        # reading .text row by row costs a round trip each.
        return self.driver.execute_script(
            """
            const seen = new Set();
            return arguments[0].filter(row => {
                if (!row.getClientRects().length) return false;
                const key = row.innerText.split('\\n')
                    .map(line => line.trim()).filter(Boolean)
                    .slice(0, 2).join('\\n');
                if (!key || seen.has(key)) return false;
                seen.add(key);
                return true;
            });
            """,
            rows,
        )

    def row_checkbox_is_checked(self, checkbox):
        """Return whether a location-row checkbox is checked."""
        return checkbox.is_selected()

    def assign_location_by_index(self, row_index):
        """Assign one visible location row."""
        rows = self.get_location_rows()

        if row_index >= len(rows):
            raise AssertionError(
                "Expected at least %s location rows, found %s"
                % (row_index + 1, len(rows))
            )

        checkbox = rows[row_index].find_element(By.XPATH, ".//input[@type='checkbox']")

        if not self.row_checkbox_is_checked(checkbox):
            label = checkbox.find_element(By.XPATH, "./ancestor::label[1]")
            self.driver.execute_script("arguments[0].click();", label)
            self.wait.until(lambda driver: self.row_checkbox_is_checked(checkbox))

    def location_is_assigned_by_index(self, row_index):
        """Return whether one visible location row is assigned."""
        rows = self.get_location_rows()
        checkbox = rows[row_index].find_element(By.XPATH, ".//input[@type='checkbox']")
        return self.row_checkbox_is_checked(checkbox)

    def get_location_discount_value_by_index(self, row_index):
        """Return one visible location row discount value."""
        rows = self.get_location_rows()
        return rows[row_index].find_element(
            By.XPATH, ".//input[contains(@name,'.discountValue')]"
        ).get_attribute("value")

    def fill_required_unassigned_location_values(self):
        """Fill any assigned location that has no discount value.

        The native form only validates and saves assigned locations, so the
        unassigned ones (850+ on staging) no longer need a value.
        """
        blank_inputs = self.driver.execute_script(
            """
            return arguments[0]
                .filter(row => row.querySelector('input[type="checkbox"]').checked)
                .map(row => row.querySelector('input[name$=".discountValue"]'))
                .filter(input => input && !input.value);
            """,
            self.get_location_rows(),
        )
        for discount_input in blank_inputs:
            discount_input.send_keys("0")

    def switch_is_on(self, locator):
        """Return whether a checkbox-style switch is on."""
        checkbox = self.wait.until(EC.presence_of_element_located(locator))
        return checkbox.is_selected()

    def ensure_switch_on(self, locator):
        """Turn a checkbox-style switch on if needed.

        The checkbox itself is visually hidden (zero-size) — toggled via its
        wrapping <label>, same as the list filter panel's Active discount
        switch.
        """
        checkbox = self.wait.until(EC.presence_of_element_located(locator))
        if not checkbox.is_selected():
            label = checkbox.find_element(By.XPATH, "./ancestor::label[1]")
            ActionChains(self.driver).move_to_element(label).click(label).perform()
            self.wait.until(
                lambda driver: driver.find_element(*locator).is_selected()
            )

    def active_switch_is_on(self):
        """Return whether Active discount switch is on."""
        return self.switch_is_on(self.ACTIVE_SWITCH)

    def all_locations_switch_is_on(self):
        """Return whether Allow discount at all locations switch is on."""
        return self.switch_is_on(self.ALL_LOCATIONS_SWITCH)

    def ensure_active_switch_on(self):
        """Turn Active discount on if needed."""
        self.ensure_switch_on(self.ACTIVE_SWITCH)

    def ensure_all_locations_switch_on(self):
        """Turn Allow discount at all locations on if needed."""
        self.ensure_switch_on(self.ALL_LOCATIONS_SWITCH)

    def _click_calendar_day(self, day):
        """Click a day cell in the react-day-picker popover by its full aria-label.

        Test data passes a bare day-of-month (e.g. "9"); the popover's
        left-hand calendar always shows the current real month, so this
        resolves against today's month/year — the same implicit
        "currently displayed month" assumption the old
        react-datepicker__day--NNN locator relied on.
        """
        target = datetime.date.today().replace(day=int(day))
        day_num = target.day
        if 11 <= (day_num % 100) <= 13:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(day_num % 10, "th")
        label = "%s, %s %d%s, %s" % (
            target.strftime("%A"), target.strftime("%B"), day_num, suffix, target.year
        )
        # contains(), not exact match: react-day-picker appends ", selected"
        # to the aria-label when the target day is already the current value
        # (the common case for a managed-fixture reset back to baseline).
        day_locator = (By.XPATH, "//button[contains(@aria-label, '%s')]" % label)
        self.wait.until(EC.element_to_be_clickable(day_locator)).click()

    def _set_calendar_time(self, time_text):
        """Set the popover's native time input from a '%I:%M %p' string.

        Deliberately skips focus() before setting the value — focusing this
        native <input type="time"> first intermittently snapped the value
        to the current wall-clock time instead of the one being set
        (reproduced live while mapping this picker), unlike every other
        React-controlled input _set_input_value() is used for.
        """
        value_24h = datetime.datetime.strptime(time_text, "%I:%M %p").strftime("%H:%M")
        time_input = self.wait.until(EC.presence_of_element_located(self.TIME_INPUT))
        self.driver.execute_script(
            """
            const input = arguments[0];
            const value = arguments[1];
            const setter = Object.getOwnPropertyDescriptor(
                window.HTMLInputElement.prototype,
                'value'
            ).set;
            setter.call(input, value);
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
            """,
            time_input,
            value_24h
        )

    def set_discount_start(self, day, time_text):
        """Set discount start date in the visible date picker."""
        start_date = self._get_date_input_by_index(0)
        self.driver.execute_script("arguments[0].click();", start_date)
        self._click_calendar_day(day)
        self._set_calendar_time(time_text)
        start_date.send_keys(Keys.ESCAPE)
        self.wait.until(
            lambda driver: time_text in self._get_date_input_by_index(0).get_attribute("value")
        )

    def get_discount_start_value(self):
        """Return discount start date value."""
        return self._get_date_input_by_index(0).get_attribute("value")

    def click_save_discount(self):
        """Click save discount, then wait for the save to land.

        Previously returned immediately after the click with no wait at
        all — same defect shape found and fixed in sites_page.py's
        click_save_new() (CI run 37612565958): the caller could check the
        list page while the browser was still on the create/edit form.
        Stays lenient (swallows a timeout) since negative/validation tests
        call this directly and expect to stay on the form after a rejected
        save.
        """
        self._fill_barcode_if_blank()
        button = self.wait.until(
            EC.element_to_be_clickable(self.SAVE_DISCOUNT_BUTTON)
        )
        self.driver.execute_script("arguments[0].click();", button)
        try:
            self.wait_for_legacy_save()
        except Exception:
            pass

    def discount_form_has_no_changes(self):
        """Return whether Save just showed the native 'No changes to save' toast.

        New behaviour on the native UI: clicking Save on a form that is
        already identical to the saved record shows this toast and does
        not navigate anywhere (the old legacy iframe form just re-saved
        silently). A managed-fixture reset that finds the record already
        at baseline hits this every time, so callers must treat it as a
        successful no-op rather than waiting for a navigation that will
        never come.
        """
        return "No changes to save" in self.get_body_text()

    def cancel_edit_discount(self):
        """Click Cancel to leave the create/edit form and return to the list."""
        self.click(self.CANCEL_BUTTON)
        self.wait_for_list_loaded()

    def _fill_barcode_if_blank(self):
        """Fill the required Barcode field from the current discount name if blank.

        New field added when Discounts moved to the native UI — required
        on every save. Most pre-existing discounts (and the managed
        fixtures that reset them) predate it and have none, so this runs
        before every save rather than only on the create/edit fill-form
        helpers, deriving a stable value from whatever name is currently
        in the form so a save is never silently blocked by it.
        """
        try:
            element = self.driver.find_element(*self.BARCODE_INPUT)
        except NoSuchElementException:
            return
        if element.get_attribute("value"):
            return
        discount_name = self.driver.find_element(
            *self.DISCOUNT_NAME_INPUT
        ).get_attribute("value")
        barcode = re.sub(r"[^A-Za-z0-9]", "", discount_name or "").upper()[:20]
        if not barcode:
            return
        element.click()
        element.send_keys(barcode)
        self.wait.until(
            lambda driver: driver.find_element(
                *self.BARCODE_INPUT
            ).get_attribute("value") == barcode
        )

    def fill_discount_form(
        self,
        discount_name,
        service_category,
        discount_amount,
        start_day,
        start_time,
        service_category_fallback=None
    ):
        """Fill the discount form with the requested active amount discount."""
        self.enter_discount_name(discount_name)
        self.select_service_category(service_category, service_category_fallback)
        self.select_amount_discount_type()
        self.set_discount_amount(discount_amount)
        self.set_discount_start(start_day, start_time)
        self.ensure_active_switch_on()
        self.set_location_discount_value_by_index(0, discount_amount)
        self.select_location_discount_type_by_index(0, "Amount")
        self.assign_location_by_index(0)
        self.fill_required_unassigned_location_values()

    def create_discount(
        self,
        discount_name,
        service_category,
        discount_amount,
        start_day,
        start_time,
        service_category_fallback=None
    ):
        """Create an active all-location amount discount and return to list."""
        self.open_create_discount()
        self.fill_discount_form(
            discount_name,
            service_category,
            discount_amount,
            start_day,
            start_time,
            service_category_fallback
        )
        self.click_save_discount()
        try:
            self.wait_for_list_loaded()
        except TimeoutException:
            error = self.get_visible_error()
            raise RuntimeError(
                "Discount save did not return to list. Page message: %s"
                % (error or "none visible")
            ) from None

    def update_discount(
        self,
        discount_name,
        service_category,
        discount_amount,
        start_day,
        start_time,
        service_category_fallback=None
    ):
        """Update an existing discount and return to list."""
        self.open_edit_discount(discount_name)
        self.fill_discount_form(
            discount_name,
            service_category,
            discount_amount,
            start_day,
            start_time,
            service_category_fallback
        )
        self.click_save_discount()
        if self.discount_form_has_no_changes():
            self.cancel_edit_discount()
        else:
            self.wait_for_list_loaded()

    def select_percentage_discount_type(self):
        """Select Percentage discount type."""
        if not self._is_discount_type_selected(self.PERCENTAGE_TYPE_OPTION):
            option = self.wait.until(
                EC.element_to_be_clickable(self.PERCENTAGE_TYPE_OPTION)
            )
            option.click()
            self.wait.until(
                lambda driver: self._is_discount_type_selected(self.PERCENTAGE_TYPE_OPTION)
            )

    def percentage_discount_type_is_selected(self):
        """Return whether Percentage discount type is selected."""
        self.wait.until(EC.presence_of_element_located(self.PERCENTAGE_TYPE_OPTION))
        return self._is_discount_type_selected(self.PERCENTAGE_TYPE_OPTION)

    def ensure_switch_off(self, locator):
        """Turn a checkbox-style switch off if needed (see ensure_switch_on)."""
        checkbox = self.wait.until(EC.presence_of_element_located(locator))
        if checkbox.is_selected():
            label = checkbox.find_element(By.XPATH, "./ancestor::label[1]")
            ActionChains(self.driver).move_to_element(label).click(label).perform()
            self.wait.until(
                lambda driver: not driver.find_element(*locator).is_selected()
            )

    def ensure_active_switch_off(self):
        """Turn Active discount switch off if needed."""
        self.ensure_switch_off(self.ACTIVE_SWITCH)

    def ensure_all_locations_switch_off(self):
        """Turn Allow discount at all locations switch off if needed."""
        self.ensure_switch_off(self.ALL_LOCATIONS_SWITCH)

    def _get_date_input_by_index(self, index):
        """Return a date input element by zero-based index."""
        inputs = self.wait.until(
            EC.presence_of_all_elements_located(self.DATE_INPUTS)
        )
        if index >= len(inputs):
            raise AssertionError(
                "Expected at least %d date inputs, found %d" % (index + 1, len(inputs))
            )
        return inputs[index]

    def set_discount_end(self, day, time_text):
        """Set discount end date in the second date picker."""
        end_date = self._get_date_input_by_index(1)
        self.driver.execute_script("arguments[0].click();", end_date)
        self._click_calendar_day(day)
        self._set_calendar_time(time_text)
        end_date.send_keys(Keys.ESCAPE)
        self.wait.until(
            lambda driver: time_text in self._get_date_input_by_index(1).get_attribute("value")
        )

    def get_discount_end_value(self):
        """Return discount end date input value."""
        return self._get_date_input_by_index(1).get_attribute("value")

    def get_selected_service_category(self):
        """Return the currently selected service category label."""
        return self.wait.until(
            EC.visibility_of_element_located(self.SELECTED_CATEGORY)
        ).text.strip()

    def click_download_button(self):
        """Click the export/download button."""
        self.wait.until(EC.element_to_be_clickable(self.DOWNLOAD_BUTTON)).click()

    def fill_percentage_discount_form(
        self,
        discount_name,
        service_category,
        discount_amount,
        start_day,
        start_time,
        service_category_fallback=None
    ):
        """Fill the discount form for a percentage discount."""
        self.enter_discount_name(discount_name)
        self.select_service_category(service_category, service_category_fallback)
        self.select_percentage_discount_type()
        self.set_discount_amount(discount_amount)
        self.set_discount_start(start_day, start_time)
        self.ensure_active_switch_on()
        self.set_location_discount_value_by_index(0, discount_amount)
        self.select_location_discount_type_by_index(0, "Percentage")
        self.assign_location_by_index(0)
        self.fill_required_unassigned_location_values()

    def create_percentage_discount(
        self,
        discount_name,
        service_category,
        discount_amount,
        start_day,
        start_time,
        service_category_fallback=None
    ):
        """Create a percentage discount and return to list."""
        self.open_create_discount()
        self.fill_percentage_discount_form(
            discount_name,
            service_category,
            discount_amount,
            start_day,
            start_time,
            service_category_fallback
        )
        self.click_save_discount()
        try:
            self.wait_for_list_loaded()
        except TimeoutException:
            error = self.get_visible_error()
            raise RuntimeError(
                "Percentage discount save did not return to list. Page message: %s"
                % (error or "none visible")
            ) from None

    def _wait_for_location_rows_hidden(self):
        """Wait until the per-location grid collapses after all-locations is toggled on.

        When RHF registers the all-locations toggle, the app hides the per-location
        assignment grid. If rows are still present the toggle did not register with
        React and saving would silently fail validation.
        """
        self.wait.until(
            lambda driver: len(driver.find_elements(*self.LOCATION_ROWS)) == 0
        )

    def fill_discount_form_all_locations(
        self,
        discount_name,
        service_category,
        discount_amount,
        start_day,
        start_time,
        service_category_fallback=None
    ):
        """Fill the discount form targeting all locations."""
        self.enter_discount_name(discount_name)
        self.select_service_category(service_category, service_category_fallback)
        self.select_amount_discount_type()
        self.set_discount_amount(discount_amount)
        self.set_discount_start(start_day, start_time)
        self.ensure_active_switch_on()
        self.ensure_all_locations_switch_on()
        self._wait_for_location_rows_hidden()

    def create_discount_all_locations(
        self,
        discount_name,
        service_category,
        discount_amount,
        start_day,
        start_time,
        service_category_fallback=None
    ):
        """Create an all-locations amount discount and return to list."""
        self.open_create_discount()
        self.fill_discount_form_all_locations(
            discount_name,
            service_category,
            discount_amount,
            start_day,
            start_time,
            service_category_fallback
        )
        self.click_save_discount()
        try:
            self.wait_for_list_loaded()
        except TimeoutException:
            error = self.get_visible_error()
            raise RuntimeError(
                "All-locations discount save did not return to list. Page message: %s"
                % (error or "none visible")
            ) from None

    def unassign_location_by_index(self, row_index):
        """Unassign one visible location row (uncheck if currently checked)."""
        rows = self.get_location_rows()
        if row_index >= len(rows):
            raise AssertionError(
                "Expected at least %s location rows, found %s"
                % (row_index + 1, len(rows))
            )
        checkbox = rows[row_index].find_element(By.XPATH, ".//input[@type='checkbox']")
        if self.row_checkbox_is_checked(checkbox):
            label = checkbox.find_element(By.XPATH, "./ancestor::label[1]")
            self.driver.execute_script("arguments[0].click();", label)
            self.wait.until(lambda driver: not self.row_checkbox_is_checked(checkbox))
