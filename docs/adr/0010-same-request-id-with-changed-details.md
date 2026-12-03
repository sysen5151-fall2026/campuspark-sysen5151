# ADR-0010: A request ID repeats one booking attempt

Date: December 2, 2026. Status: implemented. The rule was proposed in the Chapter 13 report
review and adopted by Hangting Zhu. Teammates confirm it by approving the pull request.

ADR-0008 and deviation D3 left one case without a rule. The same driver sends a request ID
again, but the lot or the booked period is different. Before this change the service returned
the first booking as if the new request had been accepted. No second hold was added, so
capacity was safe. The driver could still believe the change went through.

## Rule

A request ID stands for one booking attempt: one driver, one lot, one period.

| Case | Result |
| --- | --- |
| Same driver, same request ID, same lot and period | The first booking is returned. No second hold. |
| Same driver, same request ID, different lot or period | Refused with reason `changed_request`. The first booking is unchanged. Nothing new is held. |
| Another driver uses the request ID | Refused with a general error. No reference, lot or period is shown (ADR-0008). |
| The first booking was cancelled, the request ID is sent again | Refused with reason `cancelled`, also when the lot or period is different. No hold comes back (ADR-0009). |

To change a booking, the driver starts a new booking request, which gets a new request ID. To
drop the old one, the driver cancels it (F.8).

## Why

A retry exists for one purpose: the first reply was lost and the browser asks again. In that
case the content is the same. If the content differs, it is a different booking, and answering
with the old one would confirm something the driver did not ask for. Refusing is also the
safer choice for capacity: the service never has to move a hold from one lot or period to
another inside a retry.

## Where

- Requirements: SR.4, RS.1.4.3 (a repeated request returns the saved reservation and adds no
  second hold) and RS.2.5 (one reservation for each request ID). Their wording is unchanged.
  This rule says what counts as "repeated" at the product boundary.
- Functions: F.5 Recheck and Record Reservation, at the HTTP boundary in front of F.5.1.
  F.5.3.1 Match Repeated Request in the ledger is unchanged and still returns the saved record
  to its caller. The service compares that record with the request before it answers.
- Code: `_details` and `book` in `api/service.py`; the `changed_request` reply in `reserve` in
  `api/main.py`. The check runs before the commit and again after it, so two connections racing
  with one request ID and different details cannot get past it.
- The website already follows the rule. `web/static/find.js` makes a new request ID each time
  the driver presses Reserve.

## Checks

`tests/test_integration_boundaries.py`, run on December 2, 2026 (log in
`evidence/ch13/request_id_rule_tests.log`):

| Test | What was sent | Observed |
| --- | --- | --- |
| `test_same_driver_unchanged_retry_returns_the_first_booking_and_adds_no_hold` | Same body twice | Same confirmation both times; 1 saved record; Forest Home Drive shows 14 of 15 |
| `test_same_driver_request_id_with_changed_lot_or_period_is_refused` (4 cases) | Another lot; a later arrival; a longer stay; all three changed | `changed_request` each time; no confirmation or lot name in the reply; 1 saved record, still Forest Home Drive 09:00 to 11:00; A Lot still 40 of 40 |
| `test_cross_driver_request_id_replay_does_not_disclose_or_change_booking` | Another driver, same request ID | General error; nothing disclosed; 1 saved record |
| `test_changed_details_do_not_revive_a_cancelled_request_id` | Cancelled request ID, same and changed lot | `cancelled` both times; the only record stays cancelled |

The four changed-detail cases fail on the code before this change (they got the first booking
back) and pass after it. The full developer suite has 212 cases and all pass.

## Limits

Driver IDs are still fixtures, so "same driver" means the same fixture ID, not a signed-in
person. The rule compares the lot and the period. The destination is not saved with a booking,
so a retry that changes only the destination is treated as the same attempt.

Affected entities: F.5, C.5, IO.7, IO.13, SR.4, RS.1.4.3, RS.2.5. No model entity is renamed.
