# CampusPark

CampusPark helps students, staff and visitors find and reserve campus parking. This is the
SYSEN 5151 Team 25 pilot. Hangting Zhu, Junjie Luo, Yixuan Zhu and Yuxin Wang are the team.

The driver enters a destination, arrival time and stay length. The app checks a permit and
shows eligible lots. The app checks permit rights and capacity again before it saves a booking.
The staff page changes rules and lists bookings affected by a closure.

## Current build

This local Chapter 13 copy starts from commit `f9e194ec81c04fd78d108c61c004062404aa8fe7`.
This Chapter 13 source includes the November 30 fixes. The report records the exact source
revision and publication state. No main merge is claimed.

- UC.1 search, booking and saved-booking lookup work with fixture data.
- UC.2 rule changes and affected-booking reports work with a fixture staff account.
- UC.3 lets the matching driver cancel a booking before it starts. The app keeps the cancelled
  record, releases its whole time window, and makes repeated cancellation safe.
- SQLite checks and saves a capacity hold in one write transaction. Saved reservations survive restart.
- Rules and route guidance remain in memory. They reset on restart.
- Permit answers must match the driver and cover the whole stay. The fixture explicitly covers
  minute 0 to minute 1440 on one undated day. These sample values are not real permit rights.
- Permit failure refuses a booking. Route failure cannot cancel a saved booking.
- A request ID adds at most one booking. Another driver cannot use it to see that booking. The same
  driver cannot reuse it for another lot or time; that needs a new booking request (ADR-0010).
- The product has no AI adapter. AI integration and semantic containment checks are deferred.

Capacity comes from the app's booking records. The app has no parking sensors. A confirmation
does not prove that a physical space is empty. Permit and map services are fixtures. The staff
ID is not real sign-in. Notifications, live sources and production privacy remain open. Cancellation
uses the server's local clock on the same undated day; multi-day operation remains outside this pilot.

## Start the pilot

Use Python 3.12. Windows PowerShell commands, from this folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
$env:CAMPUSPARK_DB = Join-Path (Get-Location) 'data\demo.db'
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The non-AI demo needs no API key or external database. The app
creates the SQLite schema. Sample data are in `integrations/permit/client.py` and
`integrations/map/client.py`. The exact package set was tested in a fresh Windows 11 x64 venv
with Python 3.12.14. This was the same machine, not a never-used machine.

On macOS or Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip check
CAMPUSPARK_DB="$PWD/data/demo.db" .venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

The lock was first recorded on Windows. On December 2, 2026 the same lock was installed from a
new clone on macOS 26 with Python 3.12.15 and the full flow ran
(`docs/ch13-fresh-clone-check-macos.md`). Linux is covered by the GitHub Tests job only. See
`docs/setup.md`.

## Demo steps

1. Start with a new database filename, such as `data/demo-nov30.db`.
2. Enter `student01`, `Duffield Hall`, `09:00` and `2` hours on the home page.
3. Search. Forest Home Drive appears before A Lot. Their fixture walks are 11 and 14 minutes.
   Their starting capacities are 15 and 40.
4. Select Forest Home Drive. Review and confirm it. The first record in a new database is
   `RES-00001`, from `09:00` to `11:00`. Its page shows route guidance and the capacity note.
5. Open the bookings page. Use the same driver ID and reference. The same booking appears.
6. Open `/admin`. Use `admin01`. Add a Forest Home Drive closure from `09:00` to `11:00`.
   The update lists the saved booking as affected. It does not delete it.
7. Search for the same period again. Forest Home Drive is no longer offered.
8. Try `nobody` as the driver. The app returns a clear error and grants no permit rights.
9. Restart with the same database path. The booking remains. Fixture rules return. The route
   cache resets, so saved-booking lookup can show a guidance warning.

To show cancellation, make a separate booking whose start is later than the server's current
local time and whose end is before midnight. Open that booking and select **Cancel booking**.
Confirm the choice. The page changes to **Cancelled**. Search the same period again; its place
is available again. Reopen the cancelled reference after restart; it stays cancelled. The app
refuses cancellation at or after the start. Do not use the fixed 09:00 example for this check
when the current time is already later than 09:00.

The browser loads outside map tiles, scripts and some images. A browser without network access
may have reduced maps or images. The backend still uses local fixtures for booking decisions.

## Checks

```powershell
.\.venv\Scripts\python.exe -m pytest tests --ignore=tests/test_spec_acceptance.py -v
.\.venv\Scripts\python.exe tools/check_ch13_integration.py --out evidence/ch13
.\.venv\Scripts\python.exe tools/check_ch13_failure_contracts.py --out evidence/ch13
.\.venv\Scripts\python.exe tools/check_ch13_cancellation.py --out evidence/ch13
.\.venv\Scripts\python.exe -m pytest tests/test_spec_acceptance.py -v
```

The first command passed 206 cases. The first script checks 30 complete local use-case runs, two
100-request bursts, real contract data and adapter failures. It writes results and timings.
It uses temporary databases. It does not change a demo database.

The second script records real non-empty refusal values and the F.5 screening boundary. The
third script records 20 future-booking cancellation cases with full and partial time overlaps.
It records capacity before booking, after booking and after cancellation. It uses a fixed test
clock, checks repeat cancellation and reopens each database. These are technical checks.

The last command fails 20 Chapter 3 acceptance placeholders. Their criteria remain unchanged.
Developer tests do not prove stakeholder acceptance. One Starlette/httpx deprecation warning
remains; it did not fail the checks.

## Model and repository

| Path | Model role |
|---|---|
| api/ | Driver/staff HTTP routes and use-case order |
| functions/ | F.1-F.8; F.5 second-level steps; F.5.3 third-level steps (F.5.3.1 to F.5.3.3); C.5.3 Capacity Ledger |
| data/ | C.5 reservation records and SQLite schema |
| integrations/permit/ | X.C.3 identity and permit fixture |
| integrations/map/ | X.C.4 map and route fixture |
| web/ | Driver and staff pages |
| contracts/api-v1.yaml | IO contracts, version 1.3; cancellation uses IO.25/IO.26 |
| tests/ | Functional, component, contract, integration and acceptance cases |
| docs/traceability.md | Requirement, function, module and test links |
| docs/prompt-log.md | Recorded provenance and gaps |
| docs/adr/ | Build and model decisions |

The team has not supplied a project-wide license. Dependency metadata and media credits do not
grant rights to the team's own code. See `docs/dependency_inventory.csv` and the media README.
