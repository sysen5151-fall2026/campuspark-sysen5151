# Reproducible local setup

The README gives setup and demo commands. This file states the test boundary.

## Baseline and installation

The baseline is f9e194ec81c04fd78d108c61c004062404aa8fe7. This Chapter 13 source includes the
November 30 fixes. The report records the exact source revision and publication state. No main
merge is claimed. The audit used Windows 11 x64 and Python 3.12.14. It created a new venv with no
inherited project packages. Pip 25.0.1 installed from https://pypi.org/simple. The audit retained
the install report, exact versions, source wheel URLs and hashes.

The old runtime requirements were unpinned. The existing environment held FastAPI 0.143.0 and
Uvicorn 0.54.0. A fresh install chose FastAPI 0.165.0 and Uvicorn 0.55.0. Both passed the original
131 developer cases. The lock freezes all 28 installed runtime and test distributions. The
direct requirements also name exact versions and use the lock as a constraint. Use the lock
to reproduce the measured set.

The lock records Windows/Python 3.12. Other platforms need their own verified environment.
Installing Uvicorn standard extras instead of the full lock can add a platform-specific package,
such as uvloop. No macOS or Linux clean-machine test is claimed.

Update, December 2, 2026: the Chapter 13 source is now merged into main (pull request 8). The
same lock installed without changes from a new clone on macOS 26.6.2 with Python 3.12.15, and
search, booking, lookup, cancellation and a restart ran in a browser. That run used the
development Mac, so it is a fresh-clone rehearsal and still not a clean-machine test. The record
is `docs/ch13-fresh-clone-check-macos.md`. The clean-machine form remains for a teammate.

## State and reset

The app reads CAMPUSPARK_DB. Its default is data/campuspark.db. A new filename starts an empty
reservation database with the fixed rules. Stop the server and select a new filename to reset a
demo. Do not delete a file that another run still uses.

SQLite stores exactly seven reservation fields. Rules and route guidance remain in process
memory. A restart preserves bookings but resets those stores. No database contains real campus
users in this review.

The app automatically migrates an older confirmed-only reservation table to allow cancelled
status. The migration keeps all seven fields, IDs and records in one transaction. Cancellation
does not delete a row. It changes status, so capacity calculations ignore that record. A retry
of the old booking request cannot revive it. Use a new request ID for a new booking.

The pilot has no booking date. It compares the booked start minute with the server's local
clock. Set the server's clock and timezone correctly. Only a future start on the same day can
be cancelled. An already-cancelled request can be repeated at any time without another release.

## Supplied elements

dependency_inventory.csv records source wheels, hashes, versions and distribution license
metadata. Python includes SQLite. The team reuses the framework to focus on parking decisions.
No package was purchased. Hosting, printing and future hosted AI costs are outside this result.

The browser loads MapLibre GL 4.7.1 and QRCodeJS 1.0.0 from public CDNs. It also uses OpenFreeMap,
Wikimedia and USGS display resources, and an Apple Maps link. The media README records existing
image credits and terms. Outside services were not part of backend timing tests. Current service
terms and campus approval remain deployment checks. Offline browser completeness is not claimed.

## Evidence limits

The integration script uses ASGI TestClient. It runs real handlers, functions and SQLite writes.
It does not measure TCP, campus networks, browser painting or live providers. The 30 ordered runs
and two 100-request bursts are local evidence. A fresh venv on this machine is not a new-machine
test. Twenty acceptance placeholders remain open.

The final developer run passed 206 tests in that same verified locked venv. It reused the venv
from the earlier fresh installation; it was not a new install or a new-machine test. A final
package check confirms that all 28 locked distributions still match. Separate cancellation evidence
records 20 independent cases, 260 local HTTP requests and 40 F.8 calls whose IO.25/IO.26 values
passed their schemas. The refused-input supplement records 12 cases and 25 actual interface
values. Its IO.13 and IO.22 samples include real non-empty refusals. These results do not add to
or relabel the earlier 328-request normal/load test series.

The non-AI product needs no model startup command. A model adapter, semantic guard and model
containment test are not implemented. The user deferred AI credentials on November 30, 2026.
