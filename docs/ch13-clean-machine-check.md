# Chapter 13 clean-machine check

This record is blank. A teammate fills it after running the submitted build. Do not copy results from the development computer.

## 1. Identify the run

| Field | Actual value |
|---|---|
| Person and date | |
| Computer, OS, Python and browser versions | |
| Time zone and server-local time | |
| Published branch or tag | Pending publication: |
| Full commit ID | |
| Source ZIP name and SHA-256, if used | |
| Prior state | Never used this project / teammate machine cleared of project state: |
| How prior project state was cleared, if needed | |

Use another computer, a fresh browser profile and a new database path. Keep personal files and other projects intact. A new folder or venv on the development computer does not establish this check. Obtain the exact published Chapter 13 revision; an older `main` may not contain the fixes. Fill the version fields before calling this a release check.

## 2. Install and test

Run these commands from the checkout on Windows. Keep their output. The tested lock uses Windows and Python 3.12.

```powershell
git rev-parse HEAD
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest tests --ignore=tests/test_spec_acceptance.py -v
.\.venv\Scripts\python.exe tools/check_ch13_integration.py --out evidence/clean-machine
.\.venv\Scripts\python.exe -m pytest tests/test_spec_acceptance.py -v
```

On macOS use these instead. They were rehearsed on December 2, 2026
(`docs/ch13-fresh-clone-check-macos.md`):

```bash
git rev-parse HEAD
python3.12 --version
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip check
.venv/bin/python -m pytest tests --ignore=tests/test_spec_acceptance.py -v
.venv/bin/python tools/check_ch13_integration.py --out evidence/clean-machine
.venv/bin/python -m pytest tests/test_spec_acceptance.py -v
CAMPUSPARK_DB="$PWD/data/clean-machine-demo.db" .venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

| Check | Actual result and evidence file |
|---|---|
| Revision matches the submitted release | |
| Install finishes; `pip check` finds no broken requirements | |
| Developer tests: passed / failed / warnings / exit code | |
| Integration runner: result, request counts, bursts and output folder | |
| Separate Chapter 3 acceptance run: passed / failed / exit code | |

The old 20 acceptance placeholders deliberately fail. The developer tests do not complete those criteria. Record that result separately. Do not edit an assertion or mark a placeholder passed to make the checklist green. Record each new failure with its input, expected result and actual result.

## 3. Run the browser and cancellation flow

Choose a database filename that does not already exist. Start the server:

```powershell
$env:CAMPUSPARK_DB = Join-Path (Get-Location) 'data\clean-machine-demo.db'
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in the fresh profile. External maps, scripts and some photos need internet access. Booking decisions use sample permit and map data. No product AI key is needed.

Choose an arrival later than the server-local time and a stay ending before midnight. Run during the day if no suitable future period remains. Do not change the clock to force a result. The pilot uses one undated day.

Driver: `student01`. Destination: `Duffield Hall`. Arrival: ______. Stay: ______ hours. Confirmation: ______.

| Action | Expected result | Actual result / screenshot |
|---|---|---|
| Search, choose Forest Home Drive, and review the trip. | The lot, period and fixture capacity appear. Record the initial available count. | |
| Drag the confirmation slider across. | The pass shows one confirmation, the period, address and guidance. | |
| Open My bookings with that reference and `student01`. | The same saved booking appears. A matching search has one fewer place during its period. | |
| Click Cancel booking before the start. Accept the dialog. | The page shows Cancelled and no place held. The same-period search restores the released place. | |
| Reopen the reference. Restart with the same DB, then reopen it again. | The record remains cancelled. It does not become an active hold after restart. | |
| Search with driver `nobody`. | The page gives an error and grants no permit rights. | |

Record a disabled cancellation button, timing mismatch, missing media or different count. An already-started booking is not a passed future-cancellation case. The automated suite checks refusal and repeat cases; this table records only browser actions actually performed.

## 4. Return the record

Attach this filled file, terminal output, integration results, and screenshots or a short recording. State any instruction that needed correction. Keep AI blank. This is technical reproducibility evidence, not campus approval or representative-user acceptance.

Overall outcome: ______. Open issues and evidence paths: ______.
