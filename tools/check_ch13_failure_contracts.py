"""Observe non-empty F.5 refusal flows and the actual IO.20 receiver boundary.

This checks real Python functions and temporary SQLite files, not live services or
user acceptance. It does not replace the earlier normal-path ASGI measurements.
Run: python tools/check_ch13_failure_contracts.py --out evidence/ch13
"""
import argparse
from collections import Counter
from contextlib import ExitStack
import copy
import csv
import importlib
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import yaml
from data.reservation_db import SqliteReservationStore
from tools.check_ch13_integration import validate

f5 = importlib.import_module("functions.f5_recheck_and_record_reservation")

CASES = (
    "valid", "day_start", "day_end", "blank_request_id", "boolean_start",
    "end_beyond_day", "reversed_period", "missing_permit", "not_eligible",
    "closed", "pool_full", "component_missing_capacity",
)


def contract_schemas():
    return yaml.safe_load((ROOT / "contracts/api-v1.yaml").read_text(encoding="utf-8"))["components"]["schemas"]


def run_case(name, directory):
    assert name in CASES
    schemas = contract_schemas()
    request = dict(request_id=name, driver_id="student01", pool_id="P-NORTH", start=540, end=660)
    eligibility = dict(driver_id="student01", status="eligible", permit="student", valid_from=0, valid_until=1440)
    rules = {"version": 1, "pools": {"P-NORTH": {"name": "North Lot", "capacity": 1,
             "permits": ["student"], "closures": []}}}
    changes = {"day_start": {"start": 0, "end": 1}, "day_end": {"start": 1439, "end": 1440},
               "blank_request_id": {"request_id": ""}, "boolean_start": {"start": True},
               "end_beyond_day": {"end": 1441}, "reversed_period": {"start": 660, "end": 540}}
    request.update(changes.get(name, {}))
    if name == "missing_permit":
        eligibility = {}
    if name == "not_eligible":
        eligibility["status"] = "invalid"
    if name == "closed":
        rules["pools"]["P-NORTH"]["closures"] = [{"start": 600, "end": 620}]
    if name == "component_missing_capacity":
        del rules["pools"]["P-NORTH"]["capacity"]
    expected_reason = {
        "blank_request_id": "missing_data", "boolean_start": "missing_data",
        "end_beyond_day": "missing_data", "reversed_period": "missing_data",
        "missing_permit": "missing_data", "not_eligible": "not_eligible", "closed": "closed",
        "pool_full": "pool_full", "component_missing_capacity": "missing_data",
    }.get(name)
    records, receiver_calls = [], []
    store = SqliteReservationStore(Path(directory) / (name + ".db"))
    source_request = copy.deepcopy(request)

    def capture(flow, schema_name, boundary, value, milliseconds=None):
        # The value is copied from the actual producer result or receiver argument.
        validate(value, schemas[schema_name], schemas, flow)
        records.append(dict(case=name, flow=flow, schema=schema_name, boundary=boundary,
                            value=copy.deepcopy(value), schema_pass=True, ms=milliseconds))

    real_recheck = f5._recheck_booking_eligibility
    real_commit = f5.commit_capacity_hold
    real_notice = f5._issue_booking_refusal

    def recheck(actual_request, actual_eligibility, actual_rules):
        capture("IO.20", "ScreenedBookingRequest", "F.5.2 actual request argument after F.5.1 returned None", actual_request)
        assert actual_request == source_request
        assert actual_request["end"] > actual_request["start"]
        return real_recheck(actual_request, actual_eligibility, actual_rules)

    def commit(actual_request, *, approved_rules, ledger):
        capture("IO.21", "EligibleBookingRequest", "F.5.3 actual request argument", actual_request)
        assert actual_request["end"] > actual_request["start"]
        began = time.perf_counter_ns()
        result = real_commit(actual_request, approved_rules=approved_rules, ledger=ledger)
        capture("IO.22", "BookingRefusalReason", "F.5.3 actual refusal_reason return value", result[2],
                (time.perf_counter_ns() - began) / 1e6)
        if result[2] is not None:
            assert result[0] is None and result[2]["request_id"] == actual_request["request_id"]
        return result

    def notice(reason, message):
        receiver_calls.append(dict(reason=reason, message=message))
        began = time.perf_counter_ns()
        result = real_notice(reason, message)
        capture("IO.13", "BookingRefusalNotice", "F.5.4 actual notice return value", result,
                (time.perf_counter_ns() - began) / 1e6)
        assert result["message"].strip() and result["reason"] == reason
        return result

    try:
        if name == "pool_full":
            seed = dict(request, request_id="already-held")
            saved, refusal, _ = f5.recheck_and_record_reservation(seed, eligibility=eligibility,
                approved_rules=rules, reservation_store=store)
            assert saved is not None and refusal is None
        before_rows = store.all()
        began = time.perf_counter_ns()
        with ExitStack() as stack:
            stack.enter_context(patch.object(f5, "_recheck_booking_eligibility", recheck))
            stack.enter_context(patch.object(f5, "commit_capacity_hold", commit))
            stack.enter_context(patch.object(f5, "_issue_booking_refusal", notice))
            if name == "component_missing_capacity":
                # Explicit component fault injection. F.5.2 normally blocks this fault earlier.
                saved, rows, refusal = f5.commit_capacity_hold(request, approved_rules=rules, ledger=store)
            else:
                saved, refusal, rows = f5.recheck_and_record_reservation(request, eligibility=eligibility,
                    approved_rules=rules, reservation_store=store)
        elapsed_ms = (time.perf_counter_ns() - began) / 1e6
        assert request == source_request, "Request changed while it crossed the boundary"
        assert rows == store.all()
        if expected_reason is None:
            assert saved is not None and refusal is None and len(rows) == len(before_rows) + 1
        else:
            assert saved is None and refusal["reason"] == expected_reason and rows == before_rows
        screened_out = name in changes and name not in ("day_start", "day_end")
        if screened_out:
            assert not any(row["flow"] in ("IO.20", "IO.21", "IO.22") for row in records)
        if name in ("missing_permit", "not_eligible", "closed"):
            assert not any(row["flow"] in ("IO.21", "IO.22") for row in records)
        if name == "pool_full":
            actual_reason = next(row["value"] for row in records if row["flow"] == "IO.22")
            assert len(receiver_calls) == 1
            assert receiver_calls[0]["reason"] == actual_reason["reason"] == refusal["reason"]
        return dict(case=name, scope="component fault injection" if name == "component_missing_capacity" else "F.5 with real SQLite",
                    expected_reason=expected_reason, response=copy.deepcopy(refusal if refusal else saved),
                    saved_before=len(before_rows), saved_after=len(rows), elapsed_ms=elapsed_ms,
                    screening_stopped_downstream=screened_out, notice_receiver_arguments=receiver_calls,
                    observations=records, passed=True)
    finally:
        store.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="campuspark-failure-contracts-") as directory:
        cases = [run_case(name, directory) for name in CASES]
    observations = [row for case in cases for row in case["observations"]]
    counts = Counter(row["flow"] for row in observations)
    nonnull = Counter(row["flow"] for row in observations if row["value"] is not None)
    summary = dict(cases=len(cases), passed=len(cases), observed_values=len(observations),
        per_flow=dict(counts), nonnull_per_flow=dict(nonnull),
        rejected_screening_cases=sum(case["screening_stopped_downstream"] for case in cases),
        io13_reasons=sorted({row["value"]["reason"] for row in observations if row["flow"] == "IO.13"}),
        io22_reasons=sorted({row["value"]["reason"] for row in observations if row["flow"] == "IO.22" and row["value"] is not None}),
        all_assertions_passed=True,
        limits="Temporary SQLite; actual Python boundaries. Not an HTTP timing sample or user acceptance. IO.20 is the existing request passed to F.5.2, not a separate serialized message. IO.22 dictionaries are observed only at C.5.3 output; F.5.1/F.5.2 invoke the notice builder with reason/message arguments. No fabricated IO.22 objects are counted.")
    (out / "failure_contract_observations.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    (out / "failure_contract_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    flat = [{key: value for key, value in case.items() if key not in ("observations", "response", "notice_receiver_arguments")} for case in cases]
    with (out / "failure_contract_cases.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0])); writer.writeheader(); writer.writerows(flat)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
