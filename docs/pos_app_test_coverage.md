# POS App Test Coverage

Tracks automation progress against the POS App test-case sheet:
https://docs.google.com/spreadsheets/d/1AbLtVo0gwSznU-s1WRIjhbJIDpUF_ZdFqGwm4LvCy7U

Built incrementally on branch `pos-app/foundation` (off `development`) so this
work never affects the existing admin/superadmin suites. The sheet's 7 tabs
map to one `tests/pos_app/<tab>/` module each; `tests/pos_app/conftest.py`
owns the shared SAP > Companies > 'Login to' > POS App > POS Staging launch
("Base fixture" in the sheet) that every tab builds on.

Test company: `vktestcompany` (not `vkautomationcompanytest`, which the
generic superadmin Companies suite uses — different dedicated record per the
sheet). Test POS config: `VK wash 2` (site: VK Test carwash 2, lane: Wash
lane 1).

Status key: ✅ Scripted & passing · ⏭️ Skipped (sheet marks Automation=No —
manual/document-only) · ⬜ Not yet scripted.

## Access (15 TCs) — ✅ done 2026-11-17

All SAP-launch, direct-URL, and environment-banner cases for the
pre-configuration state. `tests/pos_app/access/test_pos_access.py`.

| TC ID | Status | Notes |
|---|---|---|
| PA-ACC-SL-001..007 | ✅ | SAP launch through POS App > POS Staging, Back/Close |
| PA-ACC-SL-008 | ⏭️ | Production launch — sheet marks Automation=No |
| PA-ACC-DU-001..003 | ✅ | Direct URL with/without session, reload persistence |
| PA-ACC-DU-004 | ⏭️ | Second-tab session sharing — sheet marks Automation=No |
| PA-ACC-EB-001..002 | ✅ | Dev environment banner shown + dismissible |
| PA-ACC-EB-003 | ⏭️ | Banner persistence across reload — sheet marks Automation=No. Observed live: banner reappears after reload (not yet confirmed as intended) |

Confirmed live against staging (2026-11-17): the POS home screen loads
asynchronously behind a transient "session key" message, then a
`.spinner-border`, before the real header/search/nav render —
`PosHomePage.wait_for_loaded()` polls for the search input rather than
trusting the spinner's absence alone. `/login`'s redirect for an
unauthenticated session is a client-side route guard, not an HTTP redirect —
needs a short wait, not an instant URL check (see `PosLoginPage.wait_for_login_redirect`).

## Home (25 TCs) — ⬜ not yet scripted
PA-HOM-PL-*, PA-HOM-HEA-*, PA-HOM-TIM-*, PA-HOM-LN-*, PA-HOM-SEA-*.
Header tile locators are already confirmed and implemented on `PosHomePage`
(pre-config state) — scripting this tab mostly means writing the test file.
`PA-HOM-SEA-002/003/007/009` need a POS configuration selected first (Future
Dependency: Home Categories) — build the `pos_home_configured` fixture
(Settings > POS Configuration Settings > select VK wash 2 > Accept > Update
content) before those.

## Cashier Menu (14 TCs) — ⬜ not yet scripted
PA-CSM-MEN-*, PA-CSM-MS-*, PA-CSM-SET-*, PA-CSM-CU-*, PA-CSM-LO-*.
Menu-open/disabled-state locators already confirmed and implemented on
`PosHomePage` (`open_cashier_menu`, `get_cashier_menu_items`,
`cashier_menu_item_is_disabled`). `PA-CSM-CIO-001`/`PA-CSM-REG-001` are
Not Scheduled (Future) placeholders per the sheet.

## POS Settings Screen (15 TCs) — ⬜ not yet scripted
PA-SET-*. DOM not yet confirmed live — needs its own exploration pass before
locators are trustworthy (same approach as Access: drive it once, read the
real DOM, then write the page object).

## POS Config Select (20 TCs) — ⬜ not yet scripted
PA-CFG-*. This is the tab that proves tenant isolation (`PA-CFG-DRO-003`) —
worth prioritizing once Settings is in place, since `pos_home_configured`
depends on it.

## Update Content (17 TCs) — ⬜ not yet scripted
PA-UPD-*. Needs `pos_home_configured` plus an Admin Portal-side mutation
(price/service change) to assert sync behaviour — cross-app test, heavier
setup than the other tabs.

## Home Categories (24 TCs) — ⬜ not yet scripted
PA-CAT-*. Needs `pos_home_configured`. Several TCs want "read the expected
list from Admin at runtime" rather than hard-coded values (PA-CAT-PAR-001)
— plan the Admin-side read before scripting these.
