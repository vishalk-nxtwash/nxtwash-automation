# Bug reports — admin-portal automation (2026-06-15)

---

## ~~BUG 1 — Discount partial search returns no results~~ CLOSED — Not a product bug
- **Spec:** DS-RG-002
- **Closed:** 2026-06-15
- **Resolution:** Verified manually — partial search works correctly. The automation
  was asserting too quickly before the grid refreshed (debounce/timing issue).
  Fix: `test_discounts_partial_search` now uses `wait_for_discount_row` which
  waits for the result row to appear. `xfail` marker removed.

---

## ~~BUG 2 — Discount filter "Select site" dropdown is empty~~ CLOSED — Not a product bug
- **Spec:** DS-RG-004, DS-FLT-005, DS-FLT-006
- **Closed:** 2026-06-15
- **Resolution:** Verified manually — site dropdown populates correctly; selecting
  a site and clicking "Apply filters" returns the correct filtered results.
  Fix: `skip` markers removed from DS-RG-004, DS-FLT-005, DS-FLT-006.

---

## BUG 3 — Sites: Cannot re-enable inactive sites via filter
- **Found during:** DS-DEP-004 manual verification (2026-06-15)
- **Module:** Admin Portal → Sites / Locations
- **Severity:** Medium

**Steps to reproduce**
1. Admin Portal → Sites/Locations.
2. Apply the "Inactive" filter to find inactive sites.
3. Try to re-enable (activate) an inactive site from the filtered list.

**Expected:** Inactive sites appear in the filtered list; user can select and
re-enable them.
**Actual:** After applying the inactive filter, the list does not populate —
no inactive sites are shown, so they cannot be re-enabled through the UI.

**Impact:** Once a site is deactivated it cannot be reactivated via the filter.
Blocks reverting test data (e.g. `VK AL01`) used in DS-DEP-004.

**Automation:** No automation currently covers the Sites module.
Noted in `test_deactivate_assigned_site_reflects_in_discount` skip reason.

## BUG 4 — Employees: "Last Name" input is type="email", so employees cannot be created
- **Found during:** admin suite stabilization (2026-09-27)
- **Module:** Admin Portal → Users / Employees → Add employee
- **Severity:** High

**Steps to reproduce**
1. Admin Portal → Users / Employees → Employees → + Add employee.
2. Fill First Name, Last Name (e.g. `user 4`), Email, Phone, and click Save employee.

**Expected:** The employee is created.
**Actual:** Nothing happens. The Last Name input is rendered as
`<input name="lastName" type="email">`, so the browser's validation rejects any
normal surname ("Please include an '@' in the email address") and the form is
never submitted. No error is shown on the page.

**Impact:** Employees cannot be created through the UI on staging.

**Automation:** `create_employee_if_missing` detects this and marks dependent
employee tests as xfail with this reference; they run normally once fixed.

## BUG 5 — Customers: legacy customers without "Exempt tax" cannot be edited
- **Found during:** admin suite stabilization (2026-09-27)
- **Module:** Admin Portal → Customers → Edit customer
- **Severity:** High

**Steps to reproduce**
1. Open a customer created before the "Exempt tax" field existed (e.g. `auto customer1`).
2. Change any field and click Save changes.

**Expected:** The change is saved.
**Actual:** Nothing happens and no error is shown. The browser console logs
`onValidationError {"exemptTax": "Invalid input: expected boolean, received undefined"}`
— the form schema requires a boolean the record does not have.

**Impact:** Such customers cannot be edited in the UI at all, silently.

**Automation:** `CustomersPage.ensure_boolean_fields_defined()` toggles the
checkbox on and off (sets its displayed value) before saving, as a workaround.

## BUG 6 (suspected) — Memberships: unassigned location rows are cleared but still required
- **Found during:** admin suite stabilization (2026-09-27)
- **Module:** Admin Portal → Services → Memberships → Add / Edit membership
- **Severity:** Medium (needs product confirmation)

**Observed:** After unassigning locations on the membership form, their price /
commission inputs are emptied but keep `required`, so the browser's validation
silently blocks Save ("Please fill in this field"). Every new staging site adds
another such row.

**Automation:** `MembershipsPage.fill_all_empty_location_inputs()` types `0`
into every empty row before saving. Even with every row filled, create still
does nothing — see BUG 7.

## BUG 7 — Memberships: "Save membership" on the Add form does nothing
- **Found during:** admin suite stabilization (2026-09-28)
- **Module:** Admin Portal → Services → Memberships → + Add new membership
- **Severity:** High

**Steps to reproduce**
1. Services → Memberships → + Add new membership.
2. Fill name, type (Prepaid), global price/commission, assign the first location,
   fill every location price/commission (no HTML5 `:invalid` fields remain).
3. Click **Save membership**.

**Expected:** The membership is created and the app returns to the list.
**Actual:** Nothing happens. No network request is sent (verified by wrapping
`fetch`/`XMLHttpRequest` inside the iframe), no console error, no validation
message on any tab, no error styling, and the record is never created.
**Editing** an existing membership saves normally (redirects to the list).

**Impact:** New memberships cannot be created through the UI on staging.

**Automation:** The managed-membership fixture adopts a leftover
`VK decimal …` membership and renames it via the edit form, so dependent tests
run. `test_create_new_membership_saves` is an xfail canary that reports XPASS
once create works.

## BUG 8 — Memberships: location assignment checkbox changes are not saved
- **Found during:** admin suite stabilization (2026-09-30)
- **Module:** Admin Portal → Services → Memberships → Edit membership → Membership settings (location grid)
- **Severity:** High

**Steps to reproduce**
1. Edit an existing membership.
2. Check (or uncheck) a location's assignment checkbox — it visually toggles
   (checked/unchecked state, correct CSS class) and stays toggled for as long
   as the form is open.
3. Click **Save membership**, then reopen the same membership.

**Expected:** The location's assignment state matches what was set in step 2.
**Actual:** The checkbox reverts to whatever it was *before* step 2 — the
click's effect is never reflected in what gets saved, even though the widget's
own visual/local state clearly updated (confirmed checked for the remainder of
the session). Isolated by elimination: reproduces with the checkbox click
alone (no price/commission field edited afterward), so it's not a field-order
or debounce interaction. No native `<input>` exists under the checkbox —
it's a custom `div`/`svg` widget with no DOM element to dispatch a native
`change` event on — consistent with a gap between the widget's own state and
whatever React Hook Form (or similar) actually serializes on Save. Affects
both directions: newly *assigning* a location and *unassigning* a
previously-assigned one are equally unreliable, which is also why several
test-managed records have accumulated un-removable stale location
assignments over repeated runs — the fixture's own cleanup step hits the
same bug.

**Impact:** Per-location price/commission overrides and location assignment
cannot be changed reliably through the UI on staging. A membership's location
assignments are effectively frozen at whatever they were when first created
(before this regression, presumably).

**Automation:** `MembershipsPage.unassign_locations_after_first()` is
best-effort (catches failures per location, logs, continues) so one
unreachable checkbox doesn't crash setup for unrelated tests. Tests that
directly assert on location-assignment changes are xfailed — see
`test_edit_managed_membership_assigns_multiple_locations`,
`test_membership_only_first_location_is_assigned`.

---

## BUG 9 — Service categories: leading/trailing whitespace is not trimmed before the duplicate-name check
- **Found during:** AWS runner CI stabilization (2026-10-07), run 37538816687
  and reproduced again identically in run 37605453851
- **Module:** Admin Portal → Services → Service categories → Add new category
- **Severity:** Low

**Steps to reproduce**
1. Note an existing active category name, e.g. "CI-AUTOTEST Category".
2. Create a new category named "  CI-AUTOTEST Category  " (same name,
   padded with leading/trailing spaces).
3. Click **Save new category**.

**Expected:** The app trims the name before comparing, and either rejects
it as a duplicate or shows a validation error — same as submitting the name
without padding.
**Actual:** The app accepts the padded name as a distinct new category and
shows "Service category succesfully created" (app's own spelling). Confirmed
deterministic across multiple CI runs — not a timing/race artifact.

**Impact:** Low — cosmetic/data-hygiene only (a near-duplicate category with
invisible leading/trailing whitespace can be created), not a functional
blocker. Each occurrence is self-healing: `_consolidate_duplicate_category()`
in `tests/admin_portal/service_categories/conftest.py` strips whitespace
when matching row names, so the next test run's setup renames the stray
record to `ZZ-DUP-...-DO-NOT-USE` automatically.

**Automation:** `test_create_category_with_whitespace_name` is xfailed —
it's asserting the rejection behavior described above as "Expected", which
does not happen.

---

## BUG 10 — Customers: editing last name shows Success but does not persist
- **Found during:** admin suite stabilization, memberships/customers module
  pass (2027-01-02/03)
- **Module:** Admin Portal → Customers → Edit customer
- **Severity:** Medium

**Steps to reproduce**
1. Open the managed test customer (e.g. `vk test auto customer1`) for edit.
2. Change Last Name (or toggle Allow invoicing) and click Save changes.

**Expected:** The new value is saved and visible after a fresh page reload.
**Actual:** The Success toast appears (the save request itself is accepted —
`CustomersPage.ensure_boolean_fields_defined()`, the BUG 5 workaround, is
already applied before every save), but a completely fresh reload searching
by the new last name finds no match, while searching by the original last
name still finds the unchanged record. Confirmed with a direct live check:
the form held the typed new value immediately before Save was clicked, and
the record was polled by fresh search for over 70 seconds afterward with no
change — ruling out search-index lag. The same symptom reproduces on Allow
invoicing (toggle, save, fresh reload shows the pre-toggle value) — also
confirmed live, in a fresh browser session with no shared/cached state —
so this isn't specific to the name field.

**Narrower than "this record can't be saved"**: on this same managed
customer, in the same CI run, editing the assigned Site and toggling
Active/Inactive both persisted correctly (`test_edit_assigned_site_persists`,
`test_activate_inactive_customer` — both passed), and creating a brand-new
customer and refreshing also persisted correctly
(`test_create_then_refresh_data_persists` — passed). So the record itself
isn't broadly unsavable, and it isn't specific to legacy customers in
general — the silent drop is specific to at least Last Name and Allow
invoicing on this record. Worth checking whether those two specifically
share something in their save-handling (e.g. a different field-update path
than site/isActive) the next time this gets product attention.

**Impact:** Last-name and Allow-invoicing edits on at least this managed
customer record cannot be verified or relied upon — the UI's own success
signal is misleading. Possibly related to BUG 5 (same customer, a
missing-field schema issue on legacy customers) but the symptom differs:
BUG 5 blocks the save outright with a console validation error and no
success signal, where this shows success yet silently drops the changed
field. Needs product confirmation of whether these share a root cause.

**Automation:** `test_edit_customer_name_persists`,
`test_edit_then_refresh_changes_persist`, and
`test_toggle_allow_invoicing_persists` are xfailed — they assert the
persistence behavior described above as "Expected", which does not happen.
