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
    # NXTDEV-4125 moved the search field into the Filter panel, which
    # search_membership() closes again via apply_filters() — reopen it to
    # check the field is still usable, matching the new UX (see
    # test_memberships_page_loads_with_primary_controls for the same fix).
    memberships_page.open_filter_panel()
    assert memberships_page.driver.find_element(
        *memberships_page.SEARCH_INPUT
    ).is_displayed()
