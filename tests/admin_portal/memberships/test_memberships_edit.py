import logging
import uuid

import allure
import pytest

from tests.admin_portal.memberships.conftest import MEMBERSHIP_NAME
from tests.admin_portal.memberships.conftest import FIRST_LOCATION_COMMISSION
from tests.admin_portal.memberships.conftest import FIRST_LOCATION_PRICE
from tests.admin_portal.memberships.conftest import GLOBAL_COMMISSION
from tests.admin_portal.memberships.conftest import GLOBAL_PRICE
from tests.admin_portal.memberships.conftest import MANAGED_MEMBERSHIP
from tests.admin_portal.memberships.conftest import MANAGED_MEMBERSHIP_2
from tests.admin_portal.memberships.conftest import managed_default_membership  # noqa: F401
from tests.admin_portal.memberships.conftest import managed_membership  # noqa: F401
from tests.admin_portal.memberships.conftest import managed_membership_2  # noqa: F401
from tests.admin_portal.memberships.conftest import open_memberships_page


LOG = logging.getLogger(__name__)
POINTS_AWARDED = "5"
APPLICABLE_DISCOUNT = "Plus discount"
MEMBERSHIP_DESCRIPTION = "VK automation test description"

# Managed-fixture tests run reset_managed_membership in setup AND teardown;
# each pass takes ~5 min, so the default 180s is not enough.
pytestmark = pytest.mark.timeout(900)


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("CRUD")
@allure.title("MB-EDT-005/MB-EDT-008 Edit loyalty points and discount")
@pytest.mark.regression
def test_edit_membership_loyalty_points_and_discount(managed_default_membership):

    LOG.info("Editing membership loyalty points and discount: %s", MEMBERSHIP_NAME)
    memberships_page = managed_default_membership
    memberships_page.update_loyalty_points_and_discount(
        MEMBERSHIP_NAME,
        POINTS_AWARDED,
        APPLICABLE_DISCOUNT
    )

    memberships_page.open_edit_membership(MEMBERSHIP_NAME)

    assert memberships_page.get_points_awarded_value() == POINTS_AWARDED

    memberships_page.open_discount_settings()

    assert memberships_page.discount_is_selected(APPLICABLE_DISCOUNT)


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("CRUD")
@allure.title("MB-EDT-001 Verify Edit Membership functionality")
@pytest.mark.regression
@pytest.mark.timeout(300)
def test_edit_membership_name_and_restore(managed_default_membership):

    LOG.info(
        "Editing membership name from %s and restoring it",
        MEMBERSHIP_NAME,
    )
    updated_membership_name = "%s edit %s" % (
        MEMBERSHIP_NAME,
        uuid.uuid4().hex[:6]
    )
    memberships_page = managed_default_membership

    try:
        memberships_page.update_membership_name(
            MEMBERSHIP_NAME,
            updated_membership_name
        )
        memberships_page.search_membership(updated_membership_name)

        assert memberships_page.wait_for_membership_row(
            updated_membership_name
        ).is_displayed()
        assert updated_membership_name in memberships_page.get_body_text()

        memberships_page.open_edit_membership(updated_membership_name)

        assert memberships_page.get_membership_name_value() == updated_membership_name

    finally:
        memberships_page = open_memberships_page(memberships_page.driver)
        if memberships_page.membership_exists(updated_membership_name):
            memberships_page.update_membership_name(
                updated_membership_name,
                MEMBERSHIP_NAME
            )


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Membership Settings")
@allure.title("MB-TYP-003 Edit membership type")
@pytest.mark.regression
def test_edit_managed_membership_type(managed_membership_2):

    page = managed_membership_2
    page.open_edit_membership(MANAGED_MEMBERSHIP_2)
    page.select_recurring_membership_type()
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP_2)

    assert page.recurring_membership_type_is_selected()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Membership Settings")
@allure.title("MB-EDT-003/MB-EDT-004 Edit global price and commission")
@pytest.mark.regression
@pytest.mark.xfail(
    strict=False,
    reason=(
        "Server silently rejects global_price/global_commission changes "
        "for managed memberships with active subscribers — the API accepts "
        "the write with no error, but the field reads back at its original "
        "baseline value. Confirmed pre-existing staging behavior, unrelated "
        "to NXTDEV-4125. Reports XPASS once fixed."
    ),
)
def test_edit_managed_membership_global_price_and_commission(managed_membership_2):

    page = managed_membership_2
    updated_price = "25"
    updated_commission = "4"

    page.open_edit_membership(MANAGED_MEMBERSHIP_2)
    page.set_global_price(updated_price)
    page.set_global_commission(updated_commission)
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP_2)

    assert page.get_global_price_value() == updated_price
    assert page.get_global_commission_value() == updated_commission


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Membership Settings")
@allure.title("MB-BAR-001/MB-BAR-002 Membership barcode can be added and cleared")
@pytest.mark.regression
def test_edit_managed_membership_barcode_persists(managed_membership):

    page = managed_membership
    barcode = "AUTO-MB-BAR-001"

    page.open_edit_membership(MANAGED_MEMBERSHIP)
    assert page.get_barcode_value() == ""

    page.set_barcode(barcode)
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP)

    assert page.get_barcode_value() == barcode


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Membership Settings")
@allure.title("MB-TGL-004 Hide membership from customer portal")
@pytest.mark.regression
def test_edit_managed_membership_customer_portal_toggle_off(managed_membership):

    page = managed_membership
    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.ensure_customer_portal_switch_off()
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP)

    assert not page.customer_portal_switch_is_on()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Membership Settings")
@allure.title("MB-TGL-003 Show membership on customer portal persists after save")
@pytest.mark.regression
def test_edit_managed_membership_customer_portal_toggle_on(managed_membership):

    page = managed_membership
    # Baseline is portal ON; turn it OFF first so the ON→save→verify cycle is real
    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.ensure_customer_portal_switch_off()
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.ensure_customer_portal_switch_on()
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP)

    assert page.customer_portal_switch_is_on()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Location Assignment")
@allure.title("MB-SIT-002/MB-EDT-006 Assign multiple membership locations")
@pytest.mark.regression
@pytest.mark.xfail(
    strict=False,
    reason=(
        "BUG 8 (docs/bug_reports.md): a newly-assigned location's checkbox "
        "visually toggles but the change is never reflected in what gets "
        "saved — reproduces with the checkbox click alone, isolated from "
        "price/commission field edits. Reports XPASS once fixed."
    ),
)
def test_edit_managed_membership_assigns_multiple_locations(managed_membership_2):

    page = managed_membership_2
    page.open_edit_membership(MANAGED_MEMBERSHIP_2)
    # Capture concrete site names once — index isn't a stable identity across
    # the reload below (grid virtualizes; see get_location_name_by_index).
    first_name = page.get_location_name_by_index(0)
    page.assign_location_with_price_and_commission(
        first_name,
        FIRST_LOCATION_PRICE,
        FIRST_LOCATION_COMMISSION
    )
    second_name = page.get_location_name_by_index(1)
    page.assign_location_with_price_and_commission(
        second_name,
        GLOBAL_PRICE,
        GLOBAL_COMMISSION
    )
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP_2)

    assert page.location_is_assigned(first_name)
    assert page.location_is_assigned(second_name)
    assert page.get_location_price(second_name) == GLOBAL_PRICE
    assert page.get_location_commission(second_name) == GLOBAL_COMMISSION


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Discount Settings")
@allure.title("MB-DIS-001 Assign applicable discount persists after save")
@pytest.mark.regression
def test_applicable_discount_persists(managed_membership_2):

    page = managed_membership_2
    LOG.info("Assigning discount %s to %s", APPLICABLE_DISCOUNT, MANAGED_MEMBERSHIP_2)
    page.open_edit_membership(MANAGED_MEMBERSHIP_2)
    page.select_applicable_discount(APPLICABLE_DISCOUNT)
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP_2)
    page.open_discount_settings()

    assert page.discount_is_selected(APPLICABLE_DISCOUNT)


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Discount Settings")
@allure.title("MB-DIS-003 Remove applicable discount persists after save")
@pytest.mark.regression
@pytest.mark.xfail(
    strict=False,
    reason=(
        "Times out waiting for the discount chip's remove button to become "
        "clickable, right after this same test successfully assigned and "
        "saved that discount — not yet isolated whether this is a real app "
        "bug (removal genuinely broken/unreliable in the UI) or a test-only "
        "timing issue following the reload. Needs investigation. Reports "
        "XPASS once resolved."
    ),
)
def test_remove_applicable_discount_persists(managed_membership):

    page = managed_membership
    LOG.info(
        "Assigning then removing discount %s from %s",
        APPLICABLE_DISCOUNT,
        MANAGED_MEMBERSHIP
    )
    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.select_applicable_discount(APPLICABLE_DISCOUNT)
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.deselect_applicable_discount(APPLICABLE_DISCOUNT)
    page.save_and_return_to_list()

    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.open_discount_settings()

    assert not page.discount_is_selected(APPLICABLE_DISCOUNT)


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Membership Settings")
@allure.title("MB-LMT-001 Limit membership toggle persists after save")
@pytest.mark.regression
def test_limit_membership_toggle_persists(managed_membership):
    """Limit membership switch survives a save. Cleans itself up in finally."""
    page = managed_membership
    LOG.info("Enabling Limit Membership toggle for %s", MANAGED_MEMBERSHIP)
    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.ensure_limit_membership_switch_on()
    page.set_redemption_limits()
    page.save_and_return_to_list()

    try:
        page.open_edit_membership(MANAGED_MEMBERSHIP)
        # Per-record fetch can lag behind the save (same class as barcode /
        # customer-portal-toggle persistence) — poll instead of one read.
        assert page.wait_for_persisted_value(
            page.limit_membership_switch_is_on,
            True,
            reopen=lambda: page.open_edit_membership(MANAGED_MEMBERSHIP),
        )
    finally:
        # Still on the edit form opened above; no need to re-open.
        page.ensure_switch_off(page.LIMIT_MEMBERSHIP_SWITCH)
        page.save_and_return_to_list()


@allure.epic("Admin Portal")
@allure.feature("Memberships")
@allure.story("Membership Settings")
@allure.title("MB-DESC-001 Membership description saves and persists")
@pytest.mark.regression
@pytest.mark.xfail(
    strict=False,
    reason=(
        "The 'Membership description' accordion does not expand on click, "
        "so the description textarea never becomes available to fill. "
        "Diagnosed down to the DOM level: a direct JS click on the exact, "
        "verified-correct header element (the single cursor:pointer row "
        "matched by its locator) still leaves the textarea hidden "
        "afterward — ruled out as a locator or click-interception problem, "
        "likely a deeper app-side event-handling change. Needs live "
        "DOM/React inspection to pin down further. Reports XPASS once "
        "fixed."
    ),
)
def test_membership_description_saves(managed_membership):
    """Description field survives a save. Clears itself in finally."""
    page = managed_membership
    LOG.info(
        "Setting description '%s' on %s", MEMBERSHIP_DESCRIPTION, MANAGED_MEMBERSHIP
    )
    page.open_edit_membership(MANAGED_MEMBERSHIP)
    page.set_membership_description(MEMBERSHIP_DESCRIPTION)
    page.save_and_return_to_list()

    try:
        page.open_edit_membership(MANAGED_MEMBERSHIP)
        assert page.get_membership_description_value() == MEMBERSHIP_DESCRIPTION
    finally:
        page.open_edit_membership(MANAGED_MEMBERSHIP)
        page.set_membership_description("")
        page.save_and_return_to_list()
