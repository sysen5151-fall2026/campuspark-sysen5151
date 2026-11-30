# ADR-0009: Cancel a future booking without losing its record

Date: November 30, 2026. Status: implemented in the local Chapter 13 source copy.

SR.6 asks the driver to cancel a future booking and release its whole booked period. The
earlier code had no cancellation route. The team request was to fill the non-AI gaps. This
change implements that existing requirement. It does not expand it to already-started bookings.

F.8 accepts a confirmation reference and driver reference as IO.25. The trusted server clock
is a separate control. The HTTP caller cannot supply that clock. The SQLite store matches both
references, checks that the start is still in the future, and sets status to cancelled in one
write transaction. A second request returns already_cancelled and releases nothing. A wrong
driver gets the same result as an unknown reference. No other driver's details are returned.

The store keeps the original seven fields. A startup migration changes the older table's status
constraint in a transaction and copies every saved field unchanged. F.4 and F.7 count confirmed
records only. F.6 shows a cancelled record as cancelled and gives no directions or held-place
claim. F.5 rejects reuse of a cancelled request ID. The driver needs a new request for a new hold.

IO.26 contains accepted, reason, reservation_id, status, released and message. The original model
already uses IO.23 and IO.24 for F.5.3 third-level flows, so cancellation uses IO.25 and IO.26.
The saved-record IO.18 now includes confirmed and cancelled status. IO.8 still describes a
confirmed booking. UC.3 is separate from the original booking sequence.

The pilot has no date field. Its operating rule uses the current server-local minute on one
day. The app refuses a first cancellation at or after the booked start. This is a conservative
local operating rule, not a new stakeholder approval. A production date and timezone policy
still needs a separate design and review.

The alternative was to delete the row. We rejected deletion because it would lose the audit
record and the request-ID history. A status change makes retries safe and supports later lookup.
An automatic cancellation after arrival was also excluded because SR.6 covers future bookings.

Technical verification includes 20 future-start cases with full and partial overlap, capacity
before booking/after booking/after cancellation, duplicate cancellation, wrong driver, started
bookings, reopen, migration and concurrent cancellation with competing bookings. The raw records
are in cancellation_cases.csv and cancellation_observations.json. These checks do not replace
the original stakeholder acceptance cases or a review of the operating rule.
