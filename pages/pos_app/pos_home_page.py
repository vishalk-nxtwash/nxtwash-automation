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

    # ── Cashier menu: Change user modal ─────────────────────────────────────
    CHANGE_USER_HEADING = (By.CSS_SELECTOR, ".auth__window__form__header")
    CHANGE_USER_CODE_INPUT = (By.CSS_SELECTOR, "input[name='employeeCode']")
    CHANGE_USER_SUBMIT = (By.CSS_SELECTOR, "button.auth__window__form__button")

    # ── Category tabs + product tiles (requires a POS configuration) ───────
    CATEGORY_TAB = (By.CSS_SELECTOR, ".scroll-group-card_container-card .card, "
                                      ".scroll-group-card_container-card .card_active")
    CATEGORY_TAB_ACTIVE_TEXT = (By.CSS_SELECTOR, ".card_active .text-active")
    PRODUCT_CARD = (By.CSS_SELECTOR, "button.product-card")
    PRODUCT_CARD_CATEGORY = (By.CSS_SELECTOR, ".product-card_package-title")
    PRODUCT_CARD_NAME = (By.CSS_SELECTOR, ".product-card_wash-title")
    PRODUCT_CARD_PRICE = (By.CSS_SELECTOR, ".product-card_price")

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

    def wait_for_scanning_lp_connected(self, timeout=30):
        """The vehicle middleware connection finishes a beat after a POS
        configuration is accepted — confirmed live (2026-11-17) it can take
        several seconds past the config-select subtitle update."""
        WebDriverWait(self.driver, timeout).until(
            lambda d: self.get_scanning_lp_status() == "Connected"
        )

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
        """Click a real, neutral tile (not a JS-synthesised body click, which
        does not fire the mousedown React listens for to detect an outside
        click — confirmed live: document.body.click() left the dropdown open)."""
        self.driver.find_element(*self.CAR_COUNT).click()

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

    def click_cashier_menu_item(self, label):
        """Click an already-open cashier dropdown item by its exact label
        (e.g. 'Settings', 'Log out', 'Change user')."""
        for el in self._cashier_menu_elements():
            if el.text.strip() == label:
                self.driver.execute_script("arguments[0].click();", el)
                return
        raise AssertionError("Cashier menu item %r not found" % label)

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

    def clear_search(self):
        """Clear via enter_text's React-compatible value setter — a plain
        .clear() only does a native-browser clear and leaves React's own
        controlled-input state (and therefore the filtered results) unchanged."""
        self.enter_text(self.SEARCH_INPUT, "")

    def get_search_result_names(self):
        return [e.text for e in self.driver.find_elements(*self.PRODUCT_CARD_NAME)]

    # ── Left nav actions ─────────────────────────────────────────────────────

    def click_left_nav_item(self, title):
        els = self.driver.find_elements(
            By.CSS_SELECTOR, "button.action-button[title='%s']" % title
        )
        if not els:
            raise AssertionError("Left nav item %r not found" % title)
        self.driver.execute_script("arguments[0].click();", els[0])

    # ── Cashier menu: Change user ───────────────────────────────────────────

    def open_change_user(self):
        self.open_cashier_menu()
        self.click_cashier_menu_item("Change user")
        self.wait.until(EC.visibility_of_element_located(self.CHANGE_USER_HEADING))

    def get_change_user_heading(self):
        return self.get_text(self.CHANGE_USER_HEADING)

    def change_user_submit_is_disabled(self):
        el = self.driver.find_element(*self.CHANGE_USER_SUBMIT)
        return el.get_attribute("disabled") is not None

    # ── Category tabs ────────────────────────────────────────────────────────

    def get_category_tabs(self):
        els = self.driver.find_elements(*self.CATEGORY_TAB)
        return [e.text.strip() for e in els if e.text.strip()]

    def get_active_category_tab(self):
        els = self.driver.find_elements(*self.CATEGORY_TAB_ACTIVE_TEXT)
        return els[0].text.strip() if els else None

    def select_category_tab(self, label):
        els = self.driver.find_elements(*self.CATEGORY_TAB)
        match = next((e for e in els if e.text.strip() == label), None)
        if match is None:
            raise AssertionError("Category tab %r not found, got: %s" % (
                label, [e.text.strip() for e in els]
            ))
        self.driver.execute_script("arguments[0].click();", match)

    # ── Product tiles ────────────────────────────────────────────────────────

    def get_product_tiles(self):
        """Return [{category, name, price, border_color}] for every visible
        product-card in the currently selected category tab."""
        cards = self.driver.find_elements(*self.PRODUCT_CARD)
        tiles = []
        for card in cards:
            category_els = card.find_elements(*self.PRODUCT_CARD_CATEGORY)
            name_els = card.find_elements(*self.PRODUCT_CARD_NAME)
            price_els = card.find_elements(*self.PRODUCT_CARD_PRICE)
            tiles.append({
                "category": category_els[0].text if category_els else "",
                "name": name_els[0].text if name_els else "",
                "price": price_els[0].text if price_els else "",
                "border_color": card.value_of_css_property("border-left-color"),
            })
        return tiles

    def click_product_tile(self, name):
        for card in self.driver.find_elements(*self.PRODUCT_CARD):
            name_els = card.find_elements(*self.PRODUCT_CARD_NAME)
            if name_els and name_els[0].text.strip() == name:
                self.driver.execute_script("arguments[0].click();", card)
                return
        raise AssertionError("Product tile %r not found" % name)
