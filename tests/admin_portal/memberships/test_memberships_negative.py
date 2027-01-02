import allure
import pytest

from tests.admin_portal.memberships.conftest import open_memberships_page
from tests.admin_portal.memberships.conftest import page_has_no_broken_state


pytestmark = [
    allure.epic("Admin Portal"),
    allure.feature("Memberships"),
    allure.story("Negative"),
]


@allure.title("Membership search remains usable with special characters")
@pytest.mark.regression
def test_memberships_special_character_search_stays_usable(browser):

    memberships_page = open_memberships_page(browser)
    memberships_page.search_membership("%%%___###")

    assert page_has_no_broken_state(memberships_page)
    # apply_filters() (called by search_membership) closes the filter
    # panel — the search field only exists inside it (confirmed live, same
    # as test_memberships_page_loads_with_primary_controls).
    memberships_page.open_filter_panel()
    assert memberships_page.driver.find_element(
        *memberships_page.SEARCH_INPUT
    ).is_displayed()
