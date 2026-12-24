# Ticket → automation log

One row per `NXTDEV-*` ticket that received a QA verdict. It connects manual testing to the
automated suite, so that tested behaviour is either automated or left manual on purpose.

- **QA result:** Passed, Failed or Partial, with the date tested.
- **Decision:** `automate` (to do), `automated`, `manual` or `blocked`, with the reason.
- **Tests:** test IDs or paths once they exist.

| Ticket | Area | QA result | Decision | Tests |
|---|---|---|---|---|
| [NXTDEV-3463](https://nxtwash.atlassian.net/browse/NXTDEV-3463) | POS → wash queue auto-refresh | Passed, 2026-12-18 (hub outage not simulated) | blocked: POS tests are not merged (`pos-app/foundation`) | – |
| [NXTDEV-4320](https://nxtwash.atlassian.net/browse/NXTDEV-4320) | Admin → role permission for push notifications | Core behaviour passed, 2026-12-23; two findings raised | automate, once the findings are answered: menu disabled, direct URL redirected, API returns 403 | – |
| [NXTDEV-3918](https://nxtwash.atlassian.net/browse/NXTDEV-3918) | Admin → vehicle membership cancel / resignup | Failed, 2026-12-23: resignup moves the pending change one billing cycle later; other criteria pending | blocked: waiting for the fix and the offer APIs | – |
