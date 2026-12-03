# ADR-0008: Protect cross-driver request-ID replay

Date: 2026-11-30. Status: implemented in the local Chapter 13 copy; human policy review pending.

Historical D3 left request-ID ownership open. The ledger returned a saved record even when a
later request named another driver. The HTTP route could expose a confirmation and replace its
guidance. A new regression reproduced this result.

The service now checks the saved driver's ID before it returns a confirmation or updates cached
guidance. A mismatch returns a general error. It reveals no reference, lot or period. The check
also follows the atomic database replay, so a second connection cannot bypass it in a race.

Same-driver retries still return the original record with no second hold. The lower-level ledger
keeps its idempotency contract. Its internal record is not a public response. Policy for changed
pool or period on a same-driver retry still needs team review. This protective local decision
does not claim new stakeholder approval.

The regression checks no disclosure, one database row and unchanged guidance for the owner.
The demo still trusts fixture driver IDs. This does not replace authentication. GET lookup sends
the fixture ID in a query string, so production authentication and logging policies remain open.

Affected entities: F.5, F.6, C.5, C.6, IO.7, IO.8, IO.9, SR.4 and SR.13. The requirement for one
saved booking per request ID is unchanged.
