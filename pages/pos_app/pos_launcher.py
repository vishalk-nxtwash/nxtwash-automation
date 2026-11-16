from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class PosLauncher:
    """Drives SAP > Companies > 'Login to' > POS App > domain selection.

    Wraps an existing, unmodified CompaniesPage (pages/superadmin/companies_page.py)
    instead of changing it — this module is additive, built for the POS app
    suite only, and must not alter the superadmin Companies suite's behaviour.

    Locators below were confirmed live against staging.nxtwash.com/companies +
    devpos.nxtwash.com on 2026-11-17 (the app-selection and domain-selection
    dialogs share the same [role="dialog"] + plain <button> shape as
    CompaniesPage's own ADMIN_PORTAL_BUTTON/AP_STAGING_BUTTON).
    """

    def __init__(self, driver, companies_page):
        self.driver = driver
        self.companies_page = companies_page

    @staticmethod
    def _dialog_button(label):
        return (
            By.XPATH,
            "//div[@role='dialog']//button[normalize-space()='%s']" % label
        )

    def open_app_selection(self, company_name):
        """Filter to company_name and open the 'Login to' app-selection modal."""
        self.companies_page.click_login_to(company_name)

    def get_dialog_options(self):
        """Return button labels visible inside the currently open dialog
        (app-selection or domain-selection — both share the same shape)."""
        WebDriverWait(self.driver, 10).until(
            EC.visibility_of_element_located((By.XPATH, "//div[@role='dialog']"))
        )
        return self.driver.execute_script(
            "return Array.from(document.querySelectorAll('[role=\"dialog\"] button'))"
            ".map(b => b.textContent.trim()).filter(t => t);"
        )

    def select_app(self, app_label):
        """Click an app option (e.g. 'POS App') inside the app-selection modal."""
        self.companies_page.click(self._dialog_button(app_label))

    def select_domain(self, domain_label):
        """Click a domain option (e.g. 'POS Staging', 'Back') inside the
        domain-selection modal that follows 'POS App'."""
        self.companies_page.click(self._dialog_button(domain_label))

    def click_back(self):
        self.select_domain("Back")

    def launch_pos_staging(self, company_name, timeout=20):
        """Full SAP -> POS App -> POS Staging flow for company_name.

        Switches the driver to the newly opened window and returns its handle.
        The new tab lands authenticated (no credential prompt) via a
        session-key URL param that devpos.nxtwash.com exchanges for a session.
        """
        existing_windows = self.driver.window_handles[:]
        self.open_app_selection(company_name)
        self.select_app("POS App")
        self.select_domain("POS Staging")

        WebDriverWait(self.driver, timeout).until(
            lambda d: len(d.window_handles) > len(existing_windows)
        )
        new_window = [
            w for w in self.driver.window_handles if w not in existing_windows
        ][0]
        self.driver.switch_to.window(new_window)
        return new_window
