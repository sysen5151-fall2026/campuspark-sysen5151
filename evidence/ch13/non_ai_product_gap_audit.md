# Chapter 13 non-AI product gap check

Date: November 30, 2026. Scope: the current isolated source at `work/ch13/repo`.

## Results added in this check

| Item | Observed result | Evidence |
|---|---|---|
| Developer regression | 206 passed; 1 existing Starlette/httpx warning; 12.08 s | repo_audit/final_developer_tests.log and .xml |
| Refusal contracts | 12 cases passed; 25 actual interface values | failure_contract_summary.json; failure_contract_observations.json |
| Non-empty refusals | 8 IO.13 notices cover missing_data, not_eligible, closed and pool_full; 2 non-empty IO.22 values cover missing_data and pool_full | failure_contract_observations.json |
| Screening boundary | 7 actual F.5.2 request arguments validate IO.20; 4 malformed requests never reach F.5.2 or the ledger | failure_contract_cases.csv |
| SR.6 future cancellation | 20 cases passed: 4 full overlaps and 16 partial overlaps | cancellation_cases.csv; cancellation_observations.json |
| Cancellation interface | 260 local ASGI HTTP requests; 40 actual F.8 calls validate IO.25 and IO.26 | cancellation_summary.json |
| Existing integration regression | 328 HTTP requests; 330 schema-checked function calls across the original 9 operations; both 100-request bursts passed on v1.3 | integration_summary.json; http_observations.json |
| Original acceptance files | File contents are byte-for-byte unchanged; all 20 deliberate placeholders still fail | acceptance_file_identity.json; locked_acceptance_placeholders.log and .xml |

The 206 tests contain the original 131 cases, 25 earlier boundary cases, 15 refusal-contract
cases, 34 cancellation cases and one new contract-signature case. The original normal/load run,
the 12 refusal scenarios and the 20 cancellation scenarios are separate evidence sets. Their
timings and counts must not be presented as one homogeneous test population.

## Four interface confirmations

The updated interface CSV has 19 non-AI records and one separate open AI record. It records
format/type/units, error or absence handling, local timing or volume, and responsibility at both
ends. The old blanket format wording was narrowed. The IO.13 row now cites eight real non-empty
notices. The IO.20/21/22 row cites the new receiver and producer observations. The SQLite row
cites actual data-access and migration tests. The IO.13 requirement link was corrected to
1.2.3, RS.1.2.2, RS.1.4.4, RS.2.7 and SR.15; 1.4.1.11 describes the report flow, not refusal.

IO.20 is the existing screened request passed to F.5.2. The code does not serialize a new
message. C.5.3 returns a real IO.22 dictionary. F.5.4 receives the reason as an argument. The
F.5.1 and F.5.2 refusal paths use reason/message arguments, so this audit does not count invented
IO.22 dictionaries on those paths. Input units remain integer minutes since midnight.

The new F.8 interface uses IO.25 Cancellation Request and IO.26 Cancellation Result. The original
model already uses IO.23 and IO.24 for F.5.3 third-level flows. The cancellation checks observed
40 calls. Mean function time was 2.9102 ms; nearest-rank p95 was 6.2807 ms; maximum was 6.5518 ms.
These timings use local temporary SQLite and fixture services, not campus-network measurements.

## Cancellation implementation and its boundary

F.8 matches the confirmation and driver. The server supplies the current minute; the client
cannot override it. A single SQLite write transaction checks the start and changes status to
cancelled. The seven saved fields and request history remain. Only confirmed records hold
capacity. An old database is migrated without deleting its saved records.

Each of the 20 cases records its input, timestamp and source hashes. It records capacity for
the full original period before booking, after booking and after cancellation: 1, 0 and 1. It
also checks a full or partial overlap before and after cancellation. A repeated cancellation
leaves the saved rows unchanged. A new request can use the released place. The old request ID
cannot revive the cancelled booking. Retrieval says cancelled and supplies no held-place claim.

Separate tests cover the wrong driver, unknown reference, the start boundary, a repeated cancel
after restart, old-schema migration, invalid time, an attempt to supply client time, staff
reports and ten simultaneous cancellation/booking workers. The mixed race releases the old
hold once and leaves at most one new active hold.

The operating rule is the same-day pilot's server-local clock. A first cancellation at or after
the start is refused. This keeps already-started bookings outside SR.6's future-booking case.
It is a local conservative rule, not a claim of stakeholder approval or multi-day readiness.

The review page's obsolete cancellation statement was removed. It now says that the driver
can cancel before the start, staff can review affected bookings, and the pilot sends no
notifications. The actual served page was checked. The booking script passed Node syntax
checking. The separately recorded browser check is not a user acceptance test.

## Source and supply status

The read-only GitHub check found main at 188873883866ad285a923ec6b878f01b64789e1e, with the same
tree as the Chapter 11/12 source. At that check time, the Chapter 13 local changes were not
merged. Later publication, if any, must be recorded separately. No write was made by this audit.

The 28-package tested lock remains unchanged. The package inventory retains exact versions,
wheel URLs, hashes and license metadata. No new dependency was needed for cancellation or the
extra checks. Media credit work is recorded separately by the parent task. The team has not
chosen a project-wide license; this work does not select one on its behalf.

The clean-machine checklist is an empty handoff form, not completed evidence. Human acceptance,
live permit/map integration, real identity, production privacy and notifications are outside
these technical results. The AI adapter remains absent as requested. Existing acceptance
criteria and their placeholder outcomes were not softened or relabeled.
