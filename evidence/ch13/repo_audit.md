# CampusPark Chapter 13 repository audit

Current follow-up: the non-AI source now passes 206 developer tests. F.8 implements future-booking
cancellation through IO.25/IO.26. Separate raw records cover 20 cancellation cases and 12 refusal
contract scenarios. The 20 original acceptance placeholders remain unchanged and failed. Read
`non_ai_product_gap_audit.md` and `repo_facts.json` for these latest results. The earlier 156-test
milestone and baseline findings below are retained as dated audit history, not the latest total.

Audit date: November 30, 2026. The original repository was read without edits. The new work is
an isolated copy at `work/ch13/repo`. It has not been pushed or merged.

## Baseline

| Item | Observed value |
|---|---|
| Original source | work/ch11_12/repo |
| Local commit | f9e194ec81c04fd78d108c61c004062404aa8fe7 |
| Source tree | 3f53b6ef9cfd144a2d46c55ef03c0c95cba33b2e |
| Original status after audit | Clean |
| Remote main, verified by parent through GitHub | 188873883866ad285a923ec6b878f01b64789e1e |
| Older clone | work/current_repo at eece617f972f7790e7dca94428ba999dfeceb843 |
| New work | Local source copy; no new git commit or remote publication claimed |

The newer source implements F.1-F.7, the F.5 second-level path, SQLite persistence, staff controls
and a browser UI. The permit and map clients are fixtures. The product has no AI adapter. ADR-0005
records that gap. Generated code provenance is distinct from a runtime product AI capability.

## Fresh test evidence

| Check | Result | Raw evidence in work/ch13/repo_audit |
|---|---|---|
| Original developer suite, existing packages | 131 passed; 1 warning; 7.40 s | developer_tests.log/xml |
| Original developer suite, new clean venv | 131 passed; 1 warning; 7.07 s | clean_developer_tests.log/xml |
| Original acceptance placeholders | 20 failed, as deliberately written | acceptance_placeholders.log/xml |
| New boundary checks before fixes | 10 failed, 5 passed | boundaries_before.log/xml |
| New permit-period checks before fixes | 9 failed, 1 passed | permit_period_before.log/xml |
| Updated source in clean venv | 156 passed; 1 warning; 8.10 s | updated_developer_tests.log/xml |
| Updated source from frozen install in a second fresh venv | 156 passed; 1 warning; 8.16 s | locked_developer_tests.log/xml |
| Frozen-install acceptance suite | 20 failed; 0.13 s; criteria unchanged | locked_acceptance_placeholders.log/xml |
| Dependency consistency | No broken requirements | lock_pip_check.log |

The warning says Starlette's httpx TestClient path is deprecated. It does not fail a test. The
acceptance suite uses explicit `assert False` placeholders. Its failure is not a completed field
test, and the new developer tests do not convert those placeholders into accepted evidence.

## Integration observations

The script `repo/tools/check_ch13_integration.py` ran real routes, functions and SQLite writes
through local ASGI TestClient. It ran 30 ordered search/book/retrieve/admin threads. It recorded
328 HTTP requests and validated 330 function-call payloads across all nine contract operations.
Checks included required fields, JSON types, enums, bounds, null handling and schema references.

The 100-request distinct-ID burst used 20 workers and one remaining place. It produced one
confirmation and 99 `pool_full` refusals. The repeated-ID burst used 100 requests and 20 workers.
Every reply held the same confirmation. Each reopened database held exactly one row.

The raw timings and nearest-rank p95 values are in `http_timing.csv`. The mean local HTTP times
were 2.7086 ms for search, 7.9915 ms for reserve, 1.9273 ms for retrieve and 2.0217 ms for admin.
The maximum reserve time was 10.3252 ms. These values do not include a real campus network,
live provider, browser render or production identity service. Thirty runs are the chosen local
sample, not a claim that Chapter 13 prescribes that exact run count.

`interface_verification.csv` records format, error behavior, timing/volume and responsibility
for 18 non-AI boundaries or flow groups. It contains a separate open AI row. `http_observations.json`
and `internal_contract_observations.json` retain actual values. `integration_summary.json` retains
load settings, machine and Python details.

## Changes and defects

| Item | Before | Current local disposition |
|---|---|---|
| DF.1 permit period | IO.3 lacked validity endpoints; missing end time could authorize booking | Contract v1.2 supplies explicit fields; F.3/F.4/F.5 reject absent or partial coverage. ADR-0007. |
| DF.2 blank destination | Historical model said options were incorrectly shown | Current baseline already refuses before permit lookup; new regression confirms it. |
| DF.3 duplicate same-driver request | Historical early API made two records | Current baseline already saves once; 100-repeat check confirms it. |
| DF.4 permit timeout | Raised adapter errors produced HTTP 500 | Service now fails closed and returns a clear error with no save. |
| DF.5 route failure | Historical early path lost the user-visible confirmation | Current F.6 already preserves saved booking and known address with a warning. The updated service also catches map transport failure during search. |
| D3 cross-driver replay | A visitor could reuse the student's request ID and receive their confirmation; guidance could change | Product boundary rejects the mismatch without a disclosed reference or changed guidance. Lower-level ledger semantics remain unchanged. ADR-0008. |
| Setup/version drift | Runtime libraries unpinned; README said reservations were in memory | Exact 28-package lock, fresh install evidence, current README and setup guide added. |
| Privacy prose | Web docs said driver ID never appears in URL; deployment said nothing leaves machine | Both statements corrected to match actual lookup query and browser resources. |

The existing test helpers now explicitly name full-day sample permit bounds. Their expected
outcomes and acceptance criteria were not weakened. The updated contract's generated files came
from `tools/gen_stubs.py`. The fixture interval is not a claim about real university permit rights.

## Acquisition and reproducibility

The existing environment had FastAPI 0.143.0 and Uvicorn 0.54.0. The unpinned fresh install chose
FastAPI 0.165.0 and Uvicorn 0.55.0. The tested lock records all 28 distributions and versions.
`dependency_inventory.csv` records their published license metadata, download URLs and wheel
SHA256 hashes. A second new venv installed the exact lock and ran the developer suite again.

The audit reused the same Windows 11 machine and Python 3.12.14 interpreter. It used new venvs
and temporary databases. It did not test a never-used or cleared teammate machine. Other OS
environments still need their own verified setup. The root project has no declared license.
The audit did not invent one. Existing media credits are in `web/static/media/README.md`.

Browser dependencies include MapLibre GL 4.7.1 and QRCodeJS 1.0.0. The browser also requests
OpenFreeMap tiles, Wikimedia and USGS display data, and can open Apple Maps. Their live
availability, service terms and campus approval were not established by these backend tests.

## Provenance and open items

The original prompt log covers September 24 to October 28. It names Hangting in several entries
and a Team 25 project user in one entry. It contains no complete Chapter 10-12 prompt/reviewer
record. The new dated entry records this audit and leaves human review pending. It does not
invent missing history or claim another team member reviewed this generation.

The historical deviation log evidences three promotions: D1 to RS.2.5, D2 to RS.1.4.3 and D4 to
RS.1.4.5. No countable rejected generation is present in the inspected log. The true rejection
total is unknown; it is not asserted to be zero.

The following gaps remain: AI and semantic containment; live permit/map services; real staff and
driver authentication; 20 acceptance placeholders; cancellation and notification features;
durable rule/guidance storage; production logging/privacy; a separate clean-machine test; and
missing historical human provenance. GET booking lookup currently places the fixture driver ID
in a query string. The scope and evidence do not establish full Chapter 13 compliance.
