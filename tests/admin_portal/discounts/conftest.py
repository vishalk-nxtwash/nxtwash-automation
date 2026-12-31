from datetime import date as _date

from pages.admin_portal.discounts_page import DiscountsPage
from tests.admin_portal._managed import managed_name
from tests.admin_portal._managed import managed_resource
from tests.admin_portal.admin_session import open_admin_path
from tests.admin_portal._data import load as _load

_D = _load("discounts")

EXISTING_DISCOUNT          = _D["reference"]["existing_discount"]
MISSING_DISCOUNT           = _D["search"]["nonexistent"]
DISCOUNT_NAME              = _D["template"]["discount_name"]
REQUESTED_SERVICE_CATEGORY = _D["reference"]["service_category"]
SERVICE_CATEGORY           = _D["reference"]["service_category"]
DISCOUNT_AMOUNT            = _D["template"]["amount"]
START_DAY                  = _D["template"]["start_day"]
START_TIME                 = _D["template"]["start_time"]

_today = _date.today()
START_VALUE = (
    _date(_today.year, _today.month, int(START_DAY)).strftime("%B")
    + f" {int(START_DAY)}, {_today.year} "
    + START_TIME
)
PERCENTAGE_DISCOUNT_NAME   = _D["percentage"]["discount_name"]
PERCENTAGE_AMOUNT          = _D["percentage"]["amount"]
ALL_LOC_DISCOUNT_NAME      = _D["reference"]["all_locations_discount"]
END_DAY                    = _D["template"]["end_day"]
END_TIME                   = _D["template"]["end_time"]
MANAGED_PERCENTAGE_DISCOUNT = managed_name("Pct Discount")


BROKEN_STATE_TEXTS = [
    "Something went wrong",
    "Internal Server Error",
    "Unauthorized",
    "Failed to fetch",
]


def page_has_no_broken_state(page):

    body_text = page.get_body_text()
    return not any(text in body_text for text in BROKEN_STATE_TEXTS)


def open_discounts_page(browser):

    open_admin_path(browser, "/services/discounts")

    discounts_page = DiscountsPage(browser)
    discounts_page.wait_for_list_loaded()
    discounts_page.reset_filters_if_active()

    return discounts_page


def create_discount_if_missing(browser, discount_name=DISCOUNT_NAME):

    discounts_page = open_discounts_page(browser)

    if discounts_page.discount_exists(discount_name):
        discounts_page.open_edit_discount(discount_name)
        discounts_page.fill_discount_form(
            discount_name,
            REQUESTED_SERVICE_CATEGORY,
            DISCOUNT_AMOUNT,
            START_DAY,
            START_TIME,
            SERVICE_CATEGORY
        )
        discounts_page.click_save_discount()
        if discounts_page.discount_form_has_no_changes():
            discounts_page.cancel_edit_discount()
        else:
            discounts_page.wait_for_list_loaded()
        return discounts_page

    discounts_page.create_discount(
        discount_name,
        REQUESTED_SERVICE_CATEGORY,
        DISCOUNT_AMOUNT,
        START_DAY,
        START_TIME,
        SERVICE_CATEGORY
    )
    discounts_page.search_discount(discount_name)
    discounts_page.wait_for_discount_row(discount_name)

    return discounts_page


def create_percentage_discount_if_missing(browser, discount_name=PERCENTAGE_DISCOUNT_NAME):

    discounts_page = open_discounts_page(browser)

    if discounts_page.discount_exists(discount_name):
        return discounts_page

    discounts_page.create_percentage_discount(
        discount_name,
        REQUESTED_SERVICE_CATEGORY,
        PERCENTAGE_AMOUNT,
        START_DAY,
        START_TIME,
        SERVICE_CATEGORY
    )
    discounts_page.search_discount(discount_name)
    discounts_page.wait_for_discount_row(discount_name)

    return discounts_page


def create_all_locations_discount_if_missing(browser, discount_name=ALL_LOC_DISCOUNT_NAME):

    discounts_page = open_discounts_page(browser)

    if discounts_page.discount_exists(discount_name):
        return discounts_page

    discounts_page.create_discount_all_locations(
        discount_name,
        REQUESTED_SERVICE_CATEGORY,
        DISCOUNT_AMOUNT,
        START_DAY,
        START_TIME,
        SERVICE_CATEGORY
    )
    discounts_page.search_discount(discount_name)
    discounts_page.wait_for_discount_row(discount_name)

    return discounts_page


# --- Managed (self-cleaning) discount --------------------------------------
# A dedicated record reset to baseline before and after each test that mutates
# it. Discounts cannot be deleted in the product, so teardown resets mutable
# fields instead of deleting. See tests/admin_portal/_managed.py.

MANAGED_DISCOUNT = managed_name("Discount")


def reset_managed_discount(browser):
    """Ensure the managed discount exists and reset its mutable fields."""
    discounts_page = open_discounts_page(browser)

    if not discounts_page.discount_exists(MANAGED_DISCOUNT):
        discounts_page.create_discount(
            MANAGED_DISCOUNT,
            REQUESTED_SERVICE_CATEGORY,
            DISCOUNT_AMOUNT,
            START_DAY,
            START_TIME,
            SERVICE_CATEGORY
        )

    # Reset mutable fields touched by tests back to a known baseline.
    # ensure_all_locations_switch_off() must run before save: if a previous
    # run left all-locations=on, saving with it on triggers BUG 4 and times out.
    discounts_page.open_edit_discount(MANAGED_DISCOUNT)
    discounts_page.set_discount_amount(DISCOUNT_AMOUNT)
    discounts_page.select_amount_discount_type()
    discounts_page.ensure_active_switch_on()
    discounts_page.ensure_all_locations_switch_off()
    # Reset dates too, end before start: the native date picker disables any
    # start day after the current end value, so a stale end left over from a
    # previous run's own date-editing test can make every day unpickable
    # once "today" has drifted into a different month than that stale end.
    # Both START_DAY/END_DAY resolve relative to the current real month (see
    # _click_calendar_day), so resetting end first with the far-later day of
    # the two is always satisfiable regardless of what was there before.
    discounts_page.set_discount_end(END_DAY, END_TIME)
    discounts_page.set_discount_start(START_DAY, START_TIME)
    discounts_page.click_save_discount()
    if discounts_page.discount_form_has_no_changes():
        # Already at baseline — nothing to persist, just leave the form.
        discounts_page.cancel_edit_discount()
    else:
        discounts_page.wait_for_list_loaded()

    return discounts_page


managed_discount = managed_resource(reset_managed_discount)

# DISCOUNT_NAME (the reference/default discount) was touched directly via
# create_discount_if_missing(browser) from 11 call sites across 6 test
# files — a plain function call, not a managed_* fixture, so it was
# invisible to the pytest_itemcollected auto-grouping hook in the root
# conftest.py (serializes tests sharing a managed_* fixture onto one xdist
# worker). That gap let concurrent tests mutate/read this same record's
# location-assignment data at once: confirmed as the cause of
# test_discount_first_location_settings_persist's intermittent smoke
# failures (AWS/GitHub Actions runs 2026-10-14) — same root cause already
# found and fixed for memberships' MEMBERSHIP_NAME this session. Wrapping
# it here, matching every other shared record in this module, closes
# that gap.
managed_default_discount = managed_resource(create_discount_if_missing)


def reset_managed_percentage_discount(browser):
    """Ensure the managed percentage discount exists and reset its mutable fields."""
    discounts_page = open_discounts_page(browser)

    if not discounts_page.discount_exists(MANAGED_PERCENTAGE_DISCOUNT):
        discounts_page.create_percentage_discount(
            MANAGED_PERCENTAGE_DISCOUNT,
            REQUESTED_SERVICE_CATEGORY,
            PERCENTAGE_AMOUNT,
            START_DAY,
            START_TIME,
            SERVICE_CATEGORY
        )

    discounts_page.open_edit_discount(MANAGED_PERCENTAGE_DISCOUNT)
    discounts_page.select_percentage_discount_type()
    discounts_page.set_discount_amount(PERCENTAGE_AMOUNT)
    discounts_page.ensure_active_switch_on()
    discounts_page.click_save_discount()
    if discounts_page.discount_form_has_no_changes():
        discounts_page.cancel_edit_discount()
    else:
        discounts_page.wait_for_list_loaded()

    return discounts_page


managed_percentage_discount = managed_resource(reset_managed_percentage_discount)
