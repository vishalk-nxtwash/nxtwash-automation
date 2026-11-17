"""Shared fixtures for the POS App suite (devpos.nxtwash.com).

Every POS screen is reached the same way: SAP > Companies > 'Login to' >
POS App > POS Staging (the sheet's "Base fixture"). This module owns that
launch sequence so every tab under tests/pos_app/ (Access, Home, Cashier
Menu, Settings, Config Select, Update Content, Home Categories) can build on
one `pos_home` fixture instead of re-deriving it.

Deliberately does not import or modify anything under tests/superadmin/ or
pages/superadmin/companies_page.py beyond using its existing public methods —
this suite must not change the superadmin Companies suite's behaviour.
"""
import pytest

from pages.pos_app.pos_home_page import PosHomePage
from pages.pos_app.pos_launcher import PosLauncher
from pages.pos_app.pos_settings_page import PosSettingsPage
from pages.superadmin.companies_page import CompaniesPage
from pages.superadmin.login_page import LoginPage
from pages.superadmin.sidebar import Sidebar

# Pre-existing staging company dedicated to POS app testing (per the test-case
# sheet's "Test company" row) — distinct from the generic superadmin Companies
# suite's vkautomationcompanytest. Never created/deleted by automation.
POS_COMPANY_NAME = "vktestcompany"

# Test POS config per the sheet's "Test POS config" row (site: VK Test
# carwash 2, lane: Wash lane 1).
POS_CONFIG_NAME = "VK wash 2"


@pytest.fixture
def companies_page(browser):
    """Log in to Superadmin and return a loaded Companies list page."""
    login_page = LoginPage(browser)
    login_page.open()
    login_page.login()
    login_page.wait_for_url("https://superadmin.nxtwash.com/")

    Sidebar(browser).open_companies()

    page = CompaniesPage(browser)
    page.wait_for_loaded()
    return page


@pytest.fixture
def pos_launcher(browser, companies_page):
    return PosLauncher(browser, companies_page)


@pytest.fixture
def pos_home(browser, pos_launcher):
    """Land on the POS home screen, authenticated, no POS configuration
    selected yet. This is the precondition every Access/Home/Cashier Menu
    test case and most Settings-tile-gating cases start from.
    """
    pos_launcher.launch_pos_staging(POS_COMPANY_NAME)
    page = PosHomePage(browser)
    page.wait_for_loaded()
    return page


@pytest.fixture
def pos_home_configured(pos_home, browser):
    """Build on `pos_home`: select VK wash 2 in Settings > POS Configuration
    Settings > Accept, then land back on a configured home screen with real
    category tiles. This is the precondition for Home Categories, most of
    Update Content, and the post-config cases in Home/Cashier Menu/Settings.
    """
    browser.get("https://devpos.nxtwash.com/settings")
    settings_page = PosSettingsPage(browser)
    settings_page.wait_for_loaded()
    settings_page.open_config_select_modal()
    settings_page.select_and_accept(POS_CONFIG_NAME)

    pos_home.go_home()
    pos_home.wait_for_loaded()
    return pos_home
