from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.common.base_page import BasePage


class PosSettingsPage(BasePage):
    """devpos.nxtwash.com/settings — the Settings screen, its POS
    Configuration Settings modal (sheet tab "POS Config Select"), and the
    "Update content / settings" tile (sheet tab "Update Content").

    All locators confirmed live against staging on 2026-11-17, including a
    full configure-and-sync pass (select VK wash 2 > Accept > tile gating
    flips > Update content tile). Named separately from
    pages/admin_portal/pos_settings_page.py, which is the unrelated Admin
    Portal "POS Settings" (device/lane) screen.
    """

    PAGE_TITLE = (By.CSS_SELECTOR, ".settings-page-pos_header-block__title")
    VERSION_LABEL = (By.CSS_SELECTOR, ".version")
    BACK_BUTTON = (By.CSS_SELECTOR, "button.settings-page-pos_back-button")
    SETTINGS_CARD = (By.CSS_SELECTOR, "button.settings-page-pos_settings-card")
    CARD_TITLE = (By.CSS_SELECTOR, ".settings-page-pos_info-block__title")
    CARD_SUBTITLE = (By.CSS_SELECTOR, ".settings-page-pos_info-block__sub-title")

    # ── Config Select modal ──────────────────────────────────────────────────
    MODAL = (By.CSS_SELECTOR, "[role='dialog']")
    MODAL_SUBTITLE = (By.CSS_SELECTOR, ".update-settings-modal_sub-title")
    MODAL_LABEL = (By.CSS_SELECTOR, ".form-select__label__text")
    MODAL_CLOSE = (By.CSS_SELECTOR, "button.add-customer-pm_close-button")
    MODAL_SELECT_CONTROL = (By.CSS_SELECTOR, "div.form-select__control")
    MODAL_SELECT_INPUT = (By.CSS_SELECTOR, ".form-select__input")
    MODAL_SELECT_PLACEHOLDER = (By.CSS_SELECTOR, ".form-select__placeholder")
    MODAL_OPTION = (By.CSS_SELECTOR, "[id^='react-select-'][id*='-option-']")
    MODAL_ACCEPT = (By.CSS_SELECTOR, "button.add-customer-pm_button-accept")

    ALL_TILE_TITLES = [
        "POS Configuration Settings", "Test hardware", "Update content / settings",
        "Remove latest detected car", "Main settings", "Select an available camera",
        "Receipt Configuration", "Delete the last transaction",
        "Tunnel Screen Configuration", "CompWash", "Cancel wash", "Clear queue",
    ]
    # Tiles never safe to click in automation — no confirmation gate observed
    # live (2026-11-17): "Delete the last transaction" executed instantly with
    # a success toast and no prompt; "Clear queue" showed no dialog either.
    # Matches the sheet's own Automation=No marking for both (PA-SET-DT-001/002).
    DESTRUCTIVE_TILE_TITLES = ["Delete the last transaction", "Clear queue"]

    # ── Page load ────────────────────────────────────────────────────────────

    def wait_for_loaded(self, timeout=20):
        WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located(self.SETTINGS_CARD)
        )

    def get_page_title(self):
        return self.get_text(self.PAGE_TITLE)

    def get_version_text(self):
        return self.get_text(self.VERSION_LABEL)

    def go_back(self):
        self.click(self.BACK_BUTTON)

    # ── Tiles ────────────────────────────────────────────────────────────────

    def _tile(self, title):
        els = self.driver.find_elements(
            By.XPATH,
            "//button[contains(@class,'settings-page-pos_settings-card')]"
            "[.//div[contains(@class,'info-block__title') and normalize-space()='%s']]"
            % title
        )
        if not els:
            raise AssertionError("Settings tile %r not found" % title)
        return els[0]

    def get_tile_titles(self):
        els = self.driver.find_elements(*self.CARD_TITLE)
        return [e.text.strip() for e in els if e.text.strip()]

    def tile_is_disabled(self, title):
        return self._tile(title).get_attribute("disabled") is not None

    def get_tile_subtitle(self, title):
        tile = self._tile(title)
        subs = tile.find_elements(*self.CARD_SUBTITLE)
        return subs[0].text if subs else ""

    def click_tile(self, title):
        if title in self.DESTRUCTIVE_TILE_TITLES:
            raise AssertionError(
                "%r has no confirmation gate (confirmed live) — never click it "
                "from automation. Covered as a documented skip instead." % title
            )
        self.driver.execute_script("arguments[0].click();", self._tile(title))

    # ── Config Select modal ─────────────────────────────────────────────────

    def open_config_select_modal(self):
        self.click_tile("POS Configuration Settings")
        self.wait.until(EC.visibility_of_element_located(self.MODAL))

    def get_modal_subtitle(self):
        return self.get_text(self.MODAL_SUBTITLE)

    def get_modal_label(self):
        return self.get_text(self.MODAL_LABEL)

    def get_select_placeholder(self):
        return self.get_text(self.MODAL_SELECT_PLACEHOLDER)

    def accept_is_disabled(self):
        return self.driver.find_element(*self.MODAL_ACCEPT).get_attribute("disabled") is not None

    def close_modal(self):
        self.click(self.MODAL_CLOSE)
        self.wait.until(EC.invisibility_of_element_located(self.MODAL))

    def select_pos_config(self, name, timeout=20, attempts=2):
        """Type-to-filter the react-select dropdown and click the matching
        option. Options only populate a beat after the control opens and
        after typing — both waited out here rather than slept blind.

        The options list is backed by an API call that occasionally takes
        longer than one `timeout` window under staging load (confirmed live
        — a 15s wait intermittently timed out even though the same flow
        succeeds within a few seconds most runs); retry the type once with a
        fresh click before giving up.
        """

        def _matching_option(d):
            opts = d.find_elements(*self.MODAL_OPTION)
            return next((o for o in opts if o.text.strip().lower() == name.lower()), None)

        last_exc = None
        for attempt in range(attempts):
            control = self.wait.until(EC.element_to_be_clickable(self.MODAL_SELECT_CONTROL))
            self.driver.execute_script("arguments[0].click();", control)
            inner_input = self.wait.until(EC.presence_of_element_located(self.MODAL_SELECT_INPUT))
            inner_input.send_keys(name)
            try:
                option = WebDriverWait(self.driver, timeout).until(_matching_option)
                self.driver.execute_script("arguments[0].click();", option)
                return
            except TimeoutException as exc:
                last_exc = exc
                inner_input.send_keys(Keys.CONTROL, "a")
                inner_input.send_keys(Keys.BACKSPACE)
        raise last_exc

    def get_dropdown_options(self, filter_text=""):
        """Open the config dropdown and return the visible option labels.

        A JS click on the outer control div alone does not open the React
        Select menu (confirmed live — screenshot showed no menu at all);
        clicking the inner input (a real focus) is what opens it. The menu
        then needs a moment to populate even with no filter text typed.
        """
        control = self.wait.until(EC.element_to_be_clickable(self.MODAL_SELECT_CONTROL))
        self.driver.execute_script("arguments[0].click();", control)
        inner_input = self.wait.until(EC.presence_of_element_located(self.MODAL_SELECT_INPUT))
        inner_input.click()
        if filter_text:
            inner_input.send_keys(filter_text)
        try:
            WebDriverWait(self.driver, 10).until(
                lambda d: d.find_elements(*self.MODAL_OPTION)
            )
        except TimeoutException:
            pass
        return [o.text.strip() for o in self.driver.find_elements(*self.MODAL_OPTION)]

    def click_accept(self):
        self.click(self.MODAL_ACCEPT)

    def select_and_accept(self, name, timeout=30):
        """Full select-VK-wash-2-and-Accept flow, waiting for the tile
        gating (not a fixed sleep) to prove it actually landed."""
        self.select_pos_config(name)
        self.click_accept()

        def _configured(d):
            return self.get_tile_subtitle("POS Configuration Settings") == name

        WebDriverWait(self.driver, timeout).until(lambda d: _configured(d))

    # ── Update Content tile ─────────────────────────────────────────────────

    UPDATE_SUCCESS_TOAST = (By.CSS_SELECTOR, ".popup-content__text")

    def get_last_update_text(self):
        return self.get_tile_subtitle("Update content / settings")

    def click_update_content(self, timeout=20):
        """Click the tile and wait for its own success toast.

        Waiting for the 'Last update' subtitle text to change is NOT
        reliable: it has minute (not second) granularity, so a sync that
        lands in the same clock minute as the previous one — e.g. right
        after select_and_accept's own auto-sync — leaves the text
        unchanged even though a real sync just happened (confirmed live:
        this intermittently timed out for exactly that reason). The toast
        ("Content / settings successfully updated") is the real signal.
        """
        self.click_tile("Update content / settings")
        self.wait.until(
            EC.text_to_be_present_in_element(
                self.UPDATE_SUCCESS_TOAST, "successfully updated"
            )
        )
