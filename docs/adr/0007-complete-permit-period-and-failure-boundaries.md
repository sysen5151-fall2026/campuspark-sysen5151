# ADR-0007: Complete permit periods and failure boundaries

Date: 2026-11-30. Status: implemented in the local Chapter 13 copy; human review pending.

Requirement 1.1.3 applies eligibility to the requested driver and period. TC-SYS-1.1.3 rejects a
missing permit end time. IO.3 v1.1 had no period fields, so F.5 accepted that missing fact (DF.1).

IO.3 v1.2 adds valid_from and valid_until. Both are integer minutes on the one undated demo day.
The interval is half-open. Eligibility requires 0 <= valid_from <= start < end <= valid_until <=
1440. Missing, Boolean, string, float or partial-period values grant no rights. F.2's helper,
F.3, F.4 and F.5 apply this rule. The fixture supplies explicit sample bounds 0 and 1440. These
are not real permit rights or a campus-approved expiration rule. A live adapter needs a reviewed
date and time-zone mapping.

Nine invalid-period cases failed before the change and now pass at the API and F.5. Existing
positive test helpers gained explicit full-day fixture bounds. Expected outcomes and acceptance
criteria were not weakened. Generated shapes were rebuilt from the updated YAML contract.

The service also catches adapter-reported timeout and connection errors. Permit failure refuses
without a save (DF.4). A map timeout with no lot data gives no options. A failed route estimate
with a known address keeps the booking and warns. These are injected adapter failures, not tests
of a live network deadline.

Affected entities: IO.3, F.2, F.3, F.4, F.5.2, C.2, C.5.2, 1.1.3, TC-SYS-1.1.3, DF.1 and DF.4.
The model and report must record this contract extension and the actual local test evidence.
