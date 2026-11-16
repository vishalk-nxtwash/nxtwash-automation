import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.common.base_page import BasePage


class PosHomePage(BasePage):
    """The POS app home screen (devpos.nxtwash.com/).

    Locators confirmed live on 2026-11-17 against a freshly SAP-launched,
    unconfigured session (no POS configuration selected yet) — this is the
    state every POS Access / POS Home / Cashier Menu / Settings-tile-gating
    test case starts from.
    """

    # ── Dev environment banner ──────────────────────────────────────────────
    DEV_BANNER = (By.CSS_SELECTOR, ".dev-environment-banner")
    DEV_BANNER_LINK = (By.CSS_SELECTOR, ".dev-environment-banner__link")
    DEV_BANNER_CLOSE = (By.CSS_SELECTOR, ".dev-environment-banner__close")

    # ── Header ───────────────────────────────────────────────────────────────
    HOME_BUTTON = (By.CSS_SELECTOR, "a.sidebar-action-button-container__home-button")
    CASHIER_TOGGLE = (By.CSS_SELECTOR, "button.header-custom__cashier-block_toggle-button")
    CASHIER_NAME = (By.CSS_SELECTOR, ".header-custom__cashier-block_user-name")
    CASH_REGISTER_STATUS = (By.CSS_SELECTOR, ".header-custom__cash-register-block_status")
    CAR_COUNT = (By.CSS_SELECTOR, ".header-custom__car-count-block_count")
    DRAWER_BALANCE = (By.CSS_SELECTOR, ".header-custom__drawer-balance-block_balance")
    DATE_LABEL = (By.CSS_SELECTOR, ".header-custom__date-time-block_label")
    TIME_LABEL = (By.CSS_SELECTOR, ".header-custom__date-time-block_count")
    SCANNING_LP_BUTTON = (By.CSS_SELECTOR, "button.header-custom__vehicle-id-block")
    SCANNING_LP_STATUS = (By.CSS_SELECTOR, ".header-custom__vehicle-id-block_status")
    TICKET_LABEL = (By.CSS_SELECTOR, ".header-custom__ticket-block_label")
    TICKET_VALUE = (By.CSS_SELECTOR, ".header-custom__ticket-block_number")

    # Cashier dropdown items (menu opened via CASHIER_TOGGLE)
    CASHIER_MENU_CLOCK_IN_OUT = (
        By.CSS_SELECTOR, "button.header-custom__cashier-block_popap-item-clock-in"
    )
    CASHIER_MENU_ITEM = (By.CSS_SELECTOR, "button.header-custom__cashier-block_popap-item")
    CASHIER_MENU_VERSION = (
        By.CSS_SELECTOR, ".settings-page-pos_header-block__version-drop"
    )

    # ── Left nav ─────────────────────────────────────────────────────────────
    LEFT_NAV_BUTTON = (By.CSS_SELECTOR, "button.action-button")

    # ── Search ───────────────────────────────────────────────────────────────
    SEARCH_INPUT = (By.CSS_SELECTOR, "input.input_search")

    _LEFT_NAV_ITEMS = ["Scan", "Customers", "Discounts", "Wash Queue", "Transactions"]

    # ── Page load ────────────────────────────────────────────────────────────

    def wait_for_loaded(self, timeout=45):
        """Wait out the async home-content load.

        A fresh landing shows a transient "session key" message, then a
        Bootstrap spinner (#body-default .spinner-border) while the home
        screen's own JS bundle fetches content, before the header/search/nav
        finally render. Polling for the search input is the reliable "home is
        actually interactive" signal — waiting on the spinner's absence alone
        can still land in the gap between spinner-gone and content-rendered.
        """
        deadline = time.time() + timeout
        last_exc = None
        while time.time() < deadline:
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located(self.SEARCH_INPUT)
                )
                return
            except TimeoutException as exc:
                last_exc = exc
                time.sleep(0.5)
        raise TimeoutException(
            "POS home did not finish loading within %ss" % timeout
        ) from last_exc

    # ── Banner ───────────────────────────────────────────────────────────────

    def banner_is_visible(self):
        els = self.driver.find_elements(*self.DEV_BANNER)
        return bool(els) and els[0].is_displayed()

    def get_banner_link_href(self):
        return self.driver.find_element(*self.DEV_BANNER_LINK).get_attribute("href")

    def dismiss_banner(self):
        self.click(self.DEV_BANNER_CLOSE)
        self.wait.until(EC.invisibility_of_element_located(self.DEV_BANNER))

    # ── Header tiles ─────────────────────────────────────────────────────────

    def get_cashier_name(self):
        return self.get_text(self.CASHIER_NAME)

    def get_cash_register_status(self):
        return self.get_text(self.CASH_REGISTER_STATUS)

    def get_car_count(self):
        return self.get_text(self.CAR_COUNT)

    def get_drawer_balance(self):
        return self.get_text(self.DRAWER_BALANCE)

    def get_date_text(self):
        return self.get_text(self.DATE_LABEL)

    def get_time_text(self):
        return self.get_text(self.TIME_LABEL)

    def scanning_lp_is_disabled(self):
        el = self.driver.find_element(*self.SCANNING_LP_BUTTON)
        return el.get_attribute("disabled") is not None

    def get_scanning_lp_status(self):
        return self.get_text(self.SCANNING_LP_STATUS)

    def get_ticket_value(self):
        return self.get_text(self.TICKET_VALUE)

    def go_home(self):
        self.click(self.HOME_BUTTON)
        self.wait_for_loaded()

    # ── Cashier menu ─────────────────────────────────────────────────────────

    def open_cashier_menu(self):
        self.click(self.CASHIER_TOGGLE)
        self.wait.until(EC.visibility_of_element_located(self.CASHIER_MENU_VERSION))

    def close_cashier_menu(self):
        self.driver.execute_script("document.body.click();")

    def get_cashier_menu_items(self):
        """Labels of every item in the open cashier dropdown, in DOM order."""
        clock = self.driver.find_elements(*self.CASHIER_MENU_CLOCK_IN_OUT)
        others = self.driver.find_elements(*self.CASHIER_MENU_ITEM)
        return [e.text.strip() for e in (clock + others) if e.text.strip()]

    def get_cashier_menu_version(self):
        return self.get_text(self.CASHIER_MENU_VERSION)

    def cashier_menu_item_is_disabled(self, label):
        for el in self._cashier_menu_elements():
            if el.text.strip() == label:
                return el.get_attribute("disabled") is not None
        raise AssertionError("Cashier menu item %r not found" % label)

    def _cashier_menu_elements(self):
        clock = self.driver.find_elements(*self.CASHIER_MENU_CLOCK_IN_OUT)
        others = self.driver.find_elements(*self.CASHIER_MENU_ITEM)
        return clock + others

    # ── Left nav ─────────────────────────────────────────────────────────────

    def get_left_nav_items(self):
        els = self.driver.find_elements(*self.LEFT_NAV_BUTTON)
        return [e.get_attribute("title") for e in els if e.get_attribute("title")]

    def left_nav_item_is_disabled(self, title):
        els = self.driver.find_elements(
            By.CSS_SELECTOR, "button.action-button[title='%s']" % title
        )
        if not els:
            raise AssertionError("Left nav item %r not found" % title)
        return els[0].get_attribute("disabled") is not None

    # ── Search ───────────────────────────────────────────────────────────────

    def get_search_placeholder(self):
        return self.driver.find_element(*self.SEARCH_INPUT).get_attribute("placeholder")

    def search_is_focused(self):
        active = self.driver.switch_to.active_element
        target = self.driver.find_element(*self.SEARCH_INPUT)
        return active.get_attribute("name") == target.get_attribute("name")

    def enter_search(self, text):
        self.enter_text(self.SEARCH_INPUT, text)
