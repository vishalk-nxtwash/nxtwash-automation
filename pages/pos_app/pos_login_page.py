from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from pages.common.base_page import BasePage


class PosLoginPage(BasePage):
    """devpos.nxtwash.com/login — shown whenever an unauthenticated browser
    hits the POS app directly (home or any deep link).

    Locators confirmed live on 2026-11-17: a cold browser.get() of
    https://devpos.nxtwash.com/ and https://devpos.nxtwash.com/settings both
    redirect here with no session.
    """

    EMAIL_INPUT = (By.CSS_SELECTOR, "input[name='email']")
    PASSWORD_INPUT = (By.CSS_SELECTOR, "input[name='password']")
    LOGIN_BUTTON = (By.CSS_SELECTOR, "button.auth__window__form__button")
    LOGIN_HEADING = (By.XPATH, "//*[normalize-space()='Log in']")

    def is_on_login_page(self):
        return "/login" in self.driver.current_url

    def wait_for_login_redirect(self, timeout=10):
        """Wait out the client-side redirect to /login for an unauthenticated
        session — it's a React route guard, not an HTTP redirect, so the URL
        changes a beat after the initial page load."""
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda d: "/login" in d.current_url
            )
        except TimeoutException:
            pass  # caller asserts on the final state for a clear failure message

    def is_loaded(self):
        els = self.driver.find_elements(*self.EMAIL_INPUT)
        return bool(els) and els[0].is_displayed()

    def wait_for_loaded(self, timeout=10):
        from selenium.webdriver.support import expected_conditions as EC
        WebDriverWait(self.driver, timeout).until(
            EC.visibility_of_element_located(self.EMAIL_INPUT)
        )
