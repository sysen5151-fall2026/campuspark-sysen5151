# Fresh clone check on macOS, December 2, 2026

This is a rehearsal of `docs/ch13-clean-machine-check.md`. It ran on the development Mac, so
it is **not** the clean-machine record. It shows that the published source installs and runs on
macOS from nothing but a clone, and it found the two corrections listed at the end. The
clean-machine form stays blank until a teammate runs it on another computer.

## Run

| Field | Value |
|---|---|
| Person and date | Hangting Zhu, December 2, 2026, 20:05 to 20:10 EST. The browser steps were driven by an AI coding assistant on his computer. |
| Computer | MacBook Pro (Apple silicon), macOS 26.6.2, Python 3.12.15 from Homebrew |
| Browser | The assistant's built-in Chromium browser, storage cleared before the run |
| Source | New clone of branch `same-request-changed-details`, commit `cc432715c5b07eb8f33bae89a5cf424eff6d1bdc`, into an empty folder |
| Prior state | This computer has an older working copy in another folder. The new clone, the new virtual environment and the new database file share nothing with it. |

## Install and test

```bash
git clone --branch same-request-changed-details https://github.com/sysen5151-fall2026/campuspark-sysen5151.git campuspark-fresh-check
cd campuspark-fresh-check
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip check
.venv/bin/python -m pytest tests --ignore=tests/test_spec_acceptance.py -q
.venv/bin/python tools/check_ch13_integration.py --out evidence/clean-machine
.venv/bin/python -m pytest tests/test_spec_acceptance.py -q
```

| Check | Result |
|---|---|
| Install from `requirements-lock.txt` | Finished, exit code 0. FastAPI 0.165.0, Uvicorn 0.55.0, SQLite 3.54.0. No package was missing. |
| `pip check` | No broken requirements found |
| Developer tests | 212 passed, 1 warning (the known Starlette and httpx notice), exit code 0 |
| Integration runner | Exit code 0, all assertions passed: 328 HTTP requests, 330 format-checked function calls, 9 operations, contract 1.3.0 |
| Chapter 3 acceptance placeholders | 20 failed, exit code 1. This is the expected state. They are not counted as passed. |

Logs are in `evidence/ch13/fresh-clone-macos/`.

## Browser flow

Server started with a database file that did not exist before:

```bash
CAMPUSPARK_DB="$PWD/data/fresh-check-demo.db" .venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8010
```

Driver `student01`, destination Duffield Hall, arrival 21:00, stay 2 hours. Server-local time
at the start was 20:05, so the booking was in the future.

| Step | Observed | Evidence |
|---|---|---|
| Server start | "Application startup complete", listening on 127.0.0.1:8010 | `server_start.txt` |
| Search | "2 lots for your trip". Forest Home Drive 11 min, 15 of 15 free. A Lot 14 min, 40 of 40 free. Student permit shown as checked. | `1-search-results.jpg` |
| Review and hold | Review page listed the lot, 21:00 to 23:00, 11 min walk and the student permit. The confirmation slider was dragged across. Pass showed RES-00001, Held, "Starts in 54 min". | `2-booking-held.jpg` |
| My bookings | Entering RES-00001 with `student01` opened the same pass. A new search showed Forest Home Drive 14 of 15. | |
| Cancel | "Cancel booking", then the browser's own confirmation box was accepted. Pass showed Cancelled, "no parking place held". A new search showed 15 of 15 again. | `3-booking-cancelled.jpg` |
| Restart | Server stopped, port confirmed closed, server started again with the same database file. RES-00001 opened and was still Cancelled. Search still 15 of 15. | `4-after-restart.jpg` |
| Unknown driver | Search with `nobody` returned "We couldn't confirm a permit for that ID" and no options. | |

The map tiles did not paint in the screenshots because the assistant's browser pane was in the
background. The list, the pass and all booking results did not depend on them.

## What this run found

1. **The lock file works on macOS with Python 3.12.** The README and `docs/setup.md` said this
   platform was untested. They now give the macOS commands and point here.
2. **After a restart the pass shows "Address: unavailable".** Route guidance is kept in memory,
   so it is gone after a restart while the booking itself is kept. `docs/setup.md` already
   states this limit. It is recorded here because a reader following the steps will see it.
3. Cancelling uses the browser's own OK/Cancel box. An automated browser has to accept it.

Not covered: another computer, another person, a browser profile that was never used, QR
decoding, the directions link, the calendar file, real permits.
