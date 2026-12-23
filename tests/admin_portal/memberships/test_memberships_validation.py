import logging
import uuid

import allure
import pytest

from tests.admin_portal.memberships.conftest import GLOBAL_COMMISSION
from tests.admin_portal.memberships.conftest import GLOBAL_PRICE
from tests.admin_portal.memberships.conftest import FIRST_LOCATION_COMMISSION
from tests.admin_portal.memberships.conftest import FIRST_LOCATION_PRICE
from tests.admin_portal.memberships.conftest import MANAGED_MEMBERSHIP
from tests.admin_portal.memberships.conftest import MEMBERSHIP_NAME
from tests.admin_portal.memberships.conftest import managed_default_membership  # noqa: F401
from tests.admin_portal.memberships.conftest import managed_membership  # noqa: F401
from tests.admin_portal.memberships.conftest import open_memberships_page
from tests.admin_portal.memberships.conftest import REDEEM_AS_SERVICE


LOG = logging.getLogger(__name__)


@pytest.mark.smoke
@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-NAM-002 Verify Membership Name is mandatory")
@pytest.mark.regression
@pytest.mark.validation
def test_membership_required_name_validation(browser):

    LOG.info("Validating required membership name")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.click_save_membership()

    assert not memberships_page.membership_name_input_is_valid()
    assert memberships_page.get_membership_name_validation_message() != ""


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MEM-VAL-003 Verify blank required form is not saved")
@pytest.mark.validation
def test_membership_blank_required_form_stays_on_form(browser):

    LOG.info("Validating blank required membership form stays on create page")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.click_save_membership()

    assert "Add new membership" in memberships_page.get_body_text()
    assert "Membership name" in memberships_page.get_body_text()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-PRI-002 Verify Global Price is mandatory")
@pytest.mark.regression
@pytest.mark.validation
def test_membership_requires_global_price(browser):

    LOG.info("Validating required global price")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("invalid-membership-missing-price")
    memberships_page.click_save_membership()

    assert not memberships_page.global_price_input_is_valid()
    assert memberships_page.get_global_price_validation_message() != ""
    assert "Add new membership" in memberships_page.get_body_text()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-NAM-003 Verify duplicate Membership Name is rejected")
@pytest.mark.regression
@pytest.mark.validation
def test_duplicate_membership_name_is_rejected(managed_default_membership):

    LOG.info("Validating duplicate membership name is rejected")
    memberships_page = managed_default_membership
    memberships_page.open_create_membership()
    memberships_page.fill_membership_form(
        MEMBERSHIP_NAME,
        "15",
        GLOBAL_COMMISSION,
        "20",
        "3"
    )
    memberships_page.click_save_membership()
    # wait_for_duplicate_membership_error() IS the assertion (it raises
    # TimeoutException if the error never shows) — a separate immediate
    # re-check here raced itself if the error is a transient toast that
    # can fade between the wait resolving true and the next read running
    # (confirmed in CI, AWS run 37743018614: the wait succeeded, then the
    # very next call to the same check saw False).
    memberships_page.wait_for_duplicate_membership_error()

    assert "Add new membership" in memberships_page.get_body_text()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-NAM-005 Verify Membership Name with only spaces")
@pytest.mark.validation
def test_spaces_only_membership_name_is_rejected(browser):

    LOG.info("Validating spaces-only membership name is rejected")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("   ")
    memberships_page.set_global_price("15")
    memberships_page.click_save_membership()

    memberships_page.wait_for_form_save_blocked()

    assert "Add new membership" in memberships_page.get_body_text()
    assert memberships_page.get_membership_name_value().strip() == ""


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-PRI-005 Verify negative Global Price is rejected")
@pytest.mark.regression
@pytest.mark.validation
def test_negative_global_price_is_rejected(browser):

    LOG.info("Validating negative global price")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("invalid-membership-negative-price")
    memberships_page.set_global_price("-1")
    memberships_page.click_save_membership()

    memberships_page.wait_for_form_save_blocked()

    assert "Add new membership" in memberships_page.get_body_text()
    # NXTDEV-4125: whether the rejected "-1" is left in the field or cleared
    # back to blank was observed to vary between runs on staging2 (its own
    # banner calls this "an unstable dev environment") — not safely
    # assertable either way. The deterministic signal is the inline format
    # error, confirmed live for both a blank and a negative price.
    assert memberships_page.get_global_price_validation_message() != ""
    # Name-field retention after a rejected save was also observed to
    # vary on staging2 — not asserted for the same reason as the
    # rejected value above.


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MEM-VAL-008 Verify alphabetic Global Price is rejected")
@pytest.mark.validation
def test_alphabetic_global_price_is_rejected(browser):

    LOG.info("Validating alphabetic global price")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("invalid-membership-alpha-price")
    memberships_page.set_global_price("abc")
    memberships_page.click_save_membership()

    memberships_page.wait_for_form_save_blocked()

    assert "Add new membership" in memberships_page.get_body_text()
    # See test_negative_global_price_is_rejected for why this checks the
    # inline error rather than the field's retained value.
    assert memberships_page.get_global_price_validation_message() != ""
    # Name-field retention after a rejected save was also observed to
    # vary on staging2 — not asserted for the same reason as the
    # rejected value above.


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-COM-003 Verify negative Global Commission is rejected")
@pytest.mark.validation
def test_negative_global_commission_is_rejected(browser):

    LOG.info("Validating negative global commission")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("invalid-membership-negative-commission")
    memberships_page.set_global_price("15")
    memberships_page.set_global_commission("-1")
    memberships_page.click_save_membership()

    memberships_page.wait_for_form_save_blocked()

    assert "Add new membership" in memberships_page.get_body_text()
    # See test_negative_global_price_is_rejected for why this checks the
    # inline error rather than the field's retained value.
    assert memberships_page.get_global_commission_validation_message() != ""
    # Name-field retention after a rejected save was also observed to
    # vary on staging2 — not asserted for the same reason as the
    # rejected value above.


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-PRI-004 Verify decimal price value")
@pytest.mark.validation
def test_decimal_global_price_is_accepted_and_saved(browser):

    membership_name = "VK decimal %s" % uuid.uuid4().hex[:6]
    # Use a non-trailing-zero decimal (15.55, not 15.50) — NXTDEV-4125's
    # refactored price display trims a trailing zero (e.g. "$15.50" renders
    # as "$15.5"), so a trailing-zero value can't distinguish "decimal
    # accepted" from "decimal silently truncated".
    decimal_price = "15.55"
    LOG.info("Validating decimal global price is accepted: %s", membership_name)
    memberships_page = open_memberships_page(browser)
    memberships_page.create_membership(
        membership_name,
        decimal_price,
        GLOBAL_COMMISSION,
        FIRST_LOCATION_PRICE,
        FIRST_LOCATION_COMMISSION
    )
    memberships_page.search_membership(membership_name)

    assert memberships_page.wait_for_membership_row(membership_name).is_displayed()
    assert memberships_page.get_membership_price(membership_name) == "$15.55"


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("MB-BAR-003 Duplicate barcode is rejected on save")
@pytest.mark.regression
@pytest.mark.validation
@pytest.mark.timeout(900)
def test_duplicate_barcode_is_rejected(managed_membership):

    page = managed_membership
    duplicate_barcode = "AUTO-DUP-BAR-001"
    LOG.info(
        "Validating duplicate barcode '%s' is rejected", duplicate_barcode
    )
    # Assign the barcode to the managed membership and save
    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.set_barcode(duplicate_barcode)
    page.save_and_return_to_list()

    # Try to set the same barcode on a second membership — expect rejection.
    # Uses a freshly-named, one-off membership rather than the shared
    # MEMBERSHIP_NAME record: this test already depends on managed_membership
    # (its own xdist_group), and a second managed_* fixture here would form a
    # separate, uniquely-combined group (pytest-xdist unions all xdist_group
    # marks on an item into one group name) instead of actually joining the
    # other MEMBERSHIP_NAME consumers' group — so it would NOT have been
    # mutually exclusive with them. A one-off name sidesteps the shared state
    # entirely instead. Confirmed in CI (AWS run 37743018614, GitHub Actions
    # run 37775700204) as open_edit_membership() timing out on MEMBERSHIP_NAME
    # while a sibling worker was mid-create on the same name.
    second_membership_name = "VK BAR %s" % uuid.uuid4().hex[:6]
    page.create_membership(
        second_membership_name,
        GLOBAL_PRICE,
        GLOBAL_COMMISSION,
        FIRST_LOCATION_PRICE,
        FIRST_LOCATION_COMMISSION
    )
    page.open_edit_membership(second_membership_name)
    page.set_barcode(duplicate_barcode)
    page.click_save_membership()
    page.wait_for_form_save_blocked()

    body = page.get_body_text().lower()
    assert (
        "already" in body or "duplicate" in body or "barcode" in body
    ), "Expected a barcode-conflict error but none was visible"


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("M-18 Verify Save is blocked with an error when no location is selected")
@pytest.mark.regression
@pytest.mark.xfail(
    strict=False,
    reason=(
        "NXTDEV-4125, reported 2026-12-04: saving a membership with every "
        "other required field filled but NO location checkbox selected "
        "shows no validation error at all and (per manual testing) silently "
        "fails to save. Confirmed live: no 'select at least one location' "
        "text appears anywhere in the page after Save is clicked, unlike "
        "the equivalent Redemption-settings check (R-05), which does show "
        "its error correctly. Reports XPASS once fixed."
    ),
)
def test_membership_requires_at_least_one_location(browser):

    LOG.info("Validating Save is blocked when no location is selected")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("VK no-location %s" % uuid.uuid4().hex[:6])
    memberships_page.set_global_price(GLOBAL_PRICE)
    memberships_page.set_global_commission(GLOBAL_COMMISSION)
    # Deliberately leave every location checkbox unselected.
    memberships_page.click_save_membership()

    body = memberships_page.get_body_text().lower()
    # NOTE: don't fall back to a bare "location" in body check — that word
    # appears on this page regardless (sidebar "Sites / Locations" link,
    # "Location price" column header), so a loose check here would always
    # pass and silently mask the real bug.
    assert "select at least one location" in body, (
        "Expected a 'select at least one location' error, got: %s" % body
    )


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("R-05 Verify Save is blocked when no redemption location is selected")
@pytest.mark.regression
@pytest.mark.xfail(
    strict=False,
    reason=(
        "NXTDEV-4125: confirmed intermittent, not deterministic either way. "
        "A standalone diagnostic script and one earlier automated run both "
        "showed the 'Select at least one redeem location' error correctly "
        "for this exact scenario (Redemption tab never visited, Save "
        "clicked from Membership settings); two later automated reruns of "
        "the identical steps showed no error at all. Consistent with "
        "staging2's general instability rather than a single deterministic "
        "bug. Reports XPASS when it lands correctly.",
    ),
)
def test_redemption_requires_at_least_one_location(browser):

    LOG.info("Validating Save is blocked when no redemption location is selected")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("VK no-redeem-loc %s" % uuid.uuid4().hex[:6])
    memberships_page.set_global_price(GLOBAL_PRICE)
    memberships_page.set_global_commission(GLOBAL_COMMISSION)
    first_location_name = memberships_page.get_location_name_by_index(0)
    memberships_page.assign_location_with_price_and_commission(
        first_location_name, FIRST_LOCATION_PRICE, FIRST_LOCATION_COMMISSION
    )
    # Deliberately never open/touch Redemption settings.
    memberships_page.click_save_membership()

    body = memberships_page.get_body_text().lower()
    assert "select at least one redeem location" in body, (
        "Expected a 'select at least one redeem location' error, got: %s" % body
    )


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("R-04 Verify Save is blocked when a selected redemption row has no wash package")
@pytest.mark.regression
def test_redemption_requires_wash_package_for_selected_location(browser):

    LOG.info("Validating Save is blocked when a redemption row has no wash package")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("VK no-wash-pkg %s" % uuid.uuid4().hex[:6])
    memberships_page.set_global_price(GLOBAL_PRICE)
    memberships_page.set_global_commission(GLOBAL_COMMISSION)
    first_location_name = memberships_page.get_location_name_by_index(0)
    memberships_page.assign_location_with_price_and_commission(
        first_location_name, FIRST_LOCATION_PRICE, FIRST_LOCATION_COMMISSION
    )
    memberships_page.open_redemption_settings()
    redeem_site = memberships_page.get_redemption_location_name_by_index(0)
    memberships_page.assign_redemption_location(redeem_site)
    # Deliberately leave the "Select service" wash-package dropdown empty.
    memberships_page.click_save_membership()

    body = memberships_page.get_body_text().lower()
    assert "wash package is required" in body, (
        "Expected a 'wash package is required' error, got: %s" % body
    )


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Validation")
@allure.title("M-19 Verify Save is blocked when a selected location has an invalid price")
@pytest.mark.regression
def test_selected_location_requires_valid_price(browser):

    LOG.info("Validating Save is blocked when a selected location's price is cleared")
    memberships_page = open_memberships_page(browser)
    memberships_page.open_create_membership()
    memberships_page.enter_membership_name("VK empty-price %s" % uuid.uuid4().hex[:6])
    memberships_page.set_global_price(GLOBAL_PRICE)
    memberships_page.set_global_commission(GLOBAL_COMMISSION)
    first_location_name = memberships_page.get_location_name_by_index(0)
    memberships_page.assign_location_with_price_and_commission(
        first_location_name, FIRST_LOCATION_PRICE, FIRST_LOCATION_COMMISSION
    )
    # Clear the price back out after assigning (checking the box auto-fills
    # it from the global value — see M-14 — so this has to be done after).
    row = memberships_page.get_location_row(first_location_name)
    price_input = memberships_page._row_price_input(row)
    memberships_page.set_grid_input_value(price_input, "")
    memberships_page.configure_redemption_settings(REDEEM_AS_SERVICE)
    memberships_page.click_save_membership()

    body = memberships_page.get_body_text().lower()
    assert "value must be in the format" in body, (
        "Expected a price-format error, got: %s" % body
    )
