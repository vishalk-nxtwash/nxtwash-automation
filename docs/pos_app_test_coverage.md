# POS App Test Coverage

Tracks automation progress against the POS App test-case sheet:
https://docs.google.com/spreadsheets/d/1AbLtVo0gwSznU-s1WRIjhbJIDpUF_ZdFqGwm4LvCy7U

Built on branch `pos-app/foundation` (off `development`) so this work never
affects the existing admin/superadmin suites. The sheet's 7 tabs map to one
`tests/pos_app/<tab>/` module each; `tests/pos_app/conftest.py` owns the
shared SAP > Companies > 'Login to' > POS App > POS Staging launch ("Base
fixture" in the sheet) that every tab builds on, plus `pos_home_configured`
(select VK wash 2 > Accept) for tabs that need an active configuration.

Test company: `vktestcompany` (not `vkautomationcompanytest`, which the
generic superadmin Companies suite uses). Test POS config: `VK wash 2`
(site: VK Test carwash 2, lane: Wash lane 1).

Status key: ✅ Scripted & passing (verified live, headless, 2026-11-17) ·
⏭️ Skipped, reason cited in-code (sheet's own Automation=No, a missing
Admin-side reader/mutation helper, or an unsafe precondition) · ⬜ Not
scripted.

**All 7 tabs scripted and green as of 2026-11-17.** 86 test cases scripted
and passing; 44 explicitly skipped with a reason (not silently dropped).

## Access (15 TCs) — ✅ 12 passing / 3 skipped
`tests/pos_app/access/test_pos_access.py`

SAP launch, direct-URL, and environment-banner cases for the
pre-configuration state. Skipped: PA-ACC-SL-008 (production launch),
PA-ACC-DU-004 (second-tab session sharing), PA-ACC-EB-003 (banner
persistence across reload — observed live: it does NOT persist, open
question for product).

Confirmed live: the POS home screen loads asynchronously behind a
transient "session key" message, then a `.spinner-border`, before the real
header/search/nav render — `PosHomePage.wait_for_loaded()` polls for the
search input rather than trusting the spinner's absence alone. `/login`'s
redirect for an unauthenticated session is a client-side route guard, not
an HTTP redirect — needs a short wait (`PosLoginPage.wait_for_login_redirect`).

## Home (25 TCs) — ✅ 21 passing / 4 skipped
`tests/pos_app/home/test_pos_home.py`

Skipped: PA-HOM-TIM-001 (company-timezone feature list unknown),
PA-HOM-LN-003 (right-edge panel purpose unconfirmed), PA-HOM-SEA-007 (no
confirmed barcode-configured test service), PA-HOM-SEA-009 (needs an
Admin-side service deactivation — see Update Content's gap).

Confirmed live: `PA-HOM-TIM-002` (device-timezone clock) is scriptable via
`browser.execute_cdp_cmd("Emulation.setTimezoneOverride", ...)` + reload.
Clearing the search field must go through `enter_text`'s React-compatible
value setter — a plain `.clear()` only does a native-browser clear and
leaves React's controlled-input state (and the filtered results) unchanged.
Left-nav items don't all navigate by URL (Transactions does; Scan/Wash
Queue open an in-place modal instead) — don't assume a URL change or try
to navigate home afterward from inside a parametrized check; each
parametrized case already gets its own fresh browser/session.

## Cashier Menu (14 TCs) — ✅ 10 passing / 4 skipped
`tests/pos_app/cashier_menu/test_pos_cashier_menu.py`

Skipped: PA-CSM-MS-004, PA-CSM-LO-002, PA-CSM-CIO-001, PA-CSM-REG-001 — all
Not Scheduled (Future) per the sheet, pending Employees/Bank Drops/Cash
Report sheets.

Confirmed live: closing the cashier dropdown via a JS `document.body.click()`
does NOT close it — React listens for a real `mousedown`, not a synthetic
`click()`. `PosHomePage.close_cashier_menu()` does a real WebDriver click on
a neutral header tile instead.

## POS Settings Screen (15 TCs) — ✅ 11 passing / 4 skipped
`tests/pos_app/settings/test_pos_settings.py`

Skipped: PA-SET-DT-001/002, PA-SET-PER-001, PA-SET-TDD-001.

**Flagged product finding**: "Delete the last transaction" and "Clear
queue" have **no confirmation gate at all** — confirmed live, "Delete the
last transaction" executed instantly with a success toast on a single
click. The sheet already marks both Automation=No for exactly this reason;
`PosSettingsPage.DESTRUCTIVE_TILE_TITLES` makes `click_tile()` refuse to
click either from automation.

## POS Config Select (20 TCs) — ✅ 13 passing / 7 skipped
`tests/pos_app/config_select/test_pos_config_select.py`

Skipped: PA-CFG-DRO-002 (no safe deactivate/reactivate fixture),
**PA-CFG-DRO-003 (P0 — no confirmed cross-company config name to prove
tenant isolation; a real coverage gap, not just a nice-to-have)**,
PA-CFG-DRO-004, PA-CFG-CC-002/003/004, PA-CFG-NEG-001.

Confirmed live: the config dropdown's option list is backed by an async
API call — opening the control alone does not populate it; typing does, but
intermittently takes longer than a single ~15s wait under staging load.
`PosSettingsPage.select_pos_config()` retries the type once before giving up.

## Update Content (17 TCs) — ✅ 7 passing / 10 skipped
`tests/pos_app/update_content/test_pos_update_content.py`

Skipped: PA-UPD-SYN-006, PA-UPD-AP-001..005 (5), PA-UPD-RS-001/002/004/005
(4) — all need an Admin Portal-side service/price mutation helper that
doesn't exist yet for this suite (no managed POS-app test service), except
RS-003 which needed no mutation and is scripted.

Confirmed live: the "Last update" subtitle has **minute, not second,**
granularity — waiting for its text to change after a click is unreliable
whenever a sync lands in the same clock minute as the previous one (e.g.
right after `select_and_accept`'s own auto-sync). `click_update_content()`
waits for the sync's own success toast (`.popup-content__text`, "Content /
settings successfully updated") instead.

## Home Categories (24 TCs) — ✅ 12 passing / 13 skipped (incl. 2 flagged)
`tests/pos_app/home_categories/test_pos_home_categories.py`

Skipped (missing Admin-side reader/mutation, same gap as Update Content):
PA-CAT-PAR-001/002/004, PA-CAT-HS-002/003, PA-CAT-DT-002. Skipped
(Not Scheduled / Automation=No / unconfirmed pairing): PA-CAT-EC-001,
PA-CAT-TU-002, PA-CAT-TA-001, PA-CAT-CP-001.

**Flagged discrepancies (PA-CAT-MEM-001, PA-CAT-DIS-001) — confirmed live,
needs product/QA input:**
- An early flat body-text read right after Accept showed Prepaid
  memberships AND a "Discount" category with tiles — but that capture
  coincided with a transient unfiltered render before the home screen's
  own tab-filter settled. In the real, steady-state UI: VK wash 2's
  Memberships tab shows **only** "Wash 2 basic membership" (Recurring) —
  no Prepaid memberships render there at all — and the real category tab
  bar is `['Hot Sale', 'Memberships', 'Wash Package', 'Gift Card',
  'Wash Extra', 'Wash Book', 'VK ASC1', 'Food']` — **no 'Discount' tab**.
- Either this is expected (Prepaid memberships inactive for this site;
  Discount sold differently, e.g. applied to a ticket rather than a
  standalone tile) or it's a real gap in VK wash 2's configuration —
  flagging rather than asserting sheet's sample data as fact.

Confirmed live: category tabs (`.scroll-group-card_container-card .card` /
`.card_active`) and product tiles (`.product-card`,
`.product-card_package-title`/`_wash-title`/`_price`, border colour via
inline style) are clean, stable selectors. Recurring membership price text
has the form `"$21.00\n/ month"` (a real newline before the period suffix).
