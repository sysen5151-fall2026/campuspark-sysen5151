"""Record 20 SR.6 future-booking cancellation checks using the real local ASGI app.

These are automated technical checks with fixture permits and a fixed server clock.
They are not a human acceptance run. The original acceptance tests remain unchanged.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from api import service
from api.main import app
from tools.check_ch13_failure_contracts import contract_schemas
from tools.check_ch13_integration import validate


def run_release_case(index, directory):
    schemas = contract_schemas()
    start = 600 + index * 10
    offset = (-30, -15, 0, 15, 30)[index % 5]
    replacement_start = start + offset
    body = dict(driver_id="student01", destination="Duffield Hall", arrival=service.clock(start), hours=1)
    replacement = dict(body, arrival=service.clock(replacement_start))
    path = str(Path(directory) / f"cancellation-{index:02d}.db")
    service.reset(path)
    calls, flows = [], []
    real_f8 = service.cancel_future_booking

    def observed(request, *, current_minutes, reservation_store):
        validate(request, schemas["CancellationRequest"], schemas, "IO.25")
        began = time.perf_counter_ns()
        result = real_f8(request, current_minutes=current_minutes, reservation_store=reservation_store)
        elapsed = (time.perf_counter_ns() - began) / 1e6
        validate(result, schemas["CancellationResult"], schemas, "IO.26")
        flows.append(dict(input=request, server_minute=current_minutes, output=result, ms=elapsed, schema_pass=True))
        return result

    def call(client, label, method, route, **kwargs):
        began = time.perf_counter_ns()
        reply = client.request(method, route, **kwargs)
        elapsed = (time.perf_counter_ns() - began) / 1e6
        assert reply.status_code == 200, (label, reply.status_code, reply.text)
        value = reply.json()
        calls.append(dict(label=label, method=method, route=route, status=reply.status_code, ms=elapsed,
            timestamp_utc=datetime.now(timezone.utc).isoformat(), input=kwargs, response=value))
        return value

    try:
        with TestClient(app) as client, patch.object(service, "current_minutes", return_value=480), patch.object(service, "cancel_future_booking", observed):
            call(client, "set_capacity", "POST", "/api/admin/controls", json={"account": "admin01", "pool_id": "forest-home", "capacity": 1})
            initial = call(client, "whole_period_before_booking", "POST", "/api/options", json=body)
            assert next(option for option in initial["options"] if option["lot_id"] == "forest-home")["remaining"] == 1
            held = call(client, "initial_booking", "POST", "/api/reserve", json=dict(body, lot_id="forest-home", request_id=f"original-{index}"))
            confirmation = held["confirmation"]
            assert held["status"] == "confirmed" and held["can_cancel"]
            held_period = call(client, "whole_period_after_booking", "POST", "/api/options", json=body)
            assert not any(option["lot_id"] == "forest-home" for option in held_period["options"])
            before = call(client, "availability_before", "POST", "/api/options", json=replacement)
            assert not any(option["lot_id"] == "forest-home" for option in before["options"])
            refused = call(client, "overlap_before", "POST", "/api/reserve", json=dict(replacement, lot_id="forest-home", request_id=f"before-{index}"))
            assert refused["reason"] == "pool_full"
            cancelled = call(client, "cancel", "POST", f"/api/reservations/{confirmation}/cancel", json={"driver_id": "student01"})
            assert cancelled["accepted"] and cancelled["released"] and cancelled["status"] == "cancelled"
            released_period = call(client, "whole_period_after_cancellation", "POST", "/api/options", json=body)
            assert next(option for option in released_period["options"] if option["lot_id"] == "forest-home")["remaining"] == 1
            after = call(client, "availability_after", "POST", "/api/options", json=replacement)
            assert next(option for option in after["options"] if option["lot_id"] == "forest-home")["remaining"] == 1
            next_booking = call(client, "overlap_after", "POST", "/api/reserve", json=dict(replacement, lot_id="forest-home", request_id=f"after-{index}"))
            assert next_booking["status"] == "confirmed" and next_booking["confirmation"] != confirmation
            retrieved = call(client, "cancelled_retrieval", "GET", f"/api/reservations/{confirmation}", params={"driver_id": "student01"})
            assert retrieved["status"] == "cancelled" and not retrieved["can_cancel"] and retrieved["guidance"] is None
            assert "confirmed and kept" not in retrieved["warning"] and "cancelled" in retrieved["note"]
            retry = call(client, "cancelled_request_retry", "POST", "/api/reserve", json=dict(body, lot_id="forest-home", request_id=f"original-{index}"))
            assert retry["reason"] == "cancelled" and "confirmation" not in retry
            before_repeat = service.records()
            repeated = call(client, "cancel_again", "POST", f"/api/reservations/{confirmation}/cancel", json={"driver_id": "student01"})
            assert repeated["accepted"] and not repeated["released"] and repeated["reason"] == "already_cancelled"
            rows = service.records()
            assert rows == before_repeat, "Repeated cancellation changed the saved holds"
            assert [row["status"] for row in rows] == ["cancelled", "confirmed"]
            validate(rows, schemas["ReservationRecords"], schemas, "IO.18")
            service.reset(path)
            assert service.records() == rows
        return dict(case=index + 1, original_start=start, original_end=start + 60,
            replacement_start=replacement_start, replacement_end=replacement_start + 60,
            overlap="full" if offset == 0 else "partial", server_minute=480,
            whole_period_capacity_before_booking=1, whole_period_capacity_after_booking=0,
            whole_period_capacity_after_cancellation=1, repeated_cancellation_extra_release=False,
            remaining_before=0, remaining_after=1, first_refusal=refused["reason"],
            replacement_status=next_booking["status"], original_status_after_reopen=rows[0]["status"],
            records_after_reopen=len(rows), passed=True, calls=calls, flows=flows)
    finally:
        service.reset(":memory:")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="campuspark-cancel-") as directory:
        cases = [run_release_case(index, directory) for index in range(20)]
    summary = dict(cases=20, passed=sum(row["passed"] for row in cases),
        recorded_at_utc=datetime.now(timezone.utc).isoformat(), contract_version="1.3.0",
        source_hashes={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
            "functions/f8_cancel_future_booking.py", "data/reservation_db.py", "api/service.py", "api/main.py", "contracts/api-v1.yaml")},
        full_overlap_cases=sum(row["overlap"] == "full" for row in cases),
        partial_overlap_cases=sum(row["overlap"] == "partial" for row in cases),
        http_requests=sum(len(row["calls"]) for row in cases),
        f8_calls_with_io25_io26_schema_checks=sum(len(row["flows"]) for row in cases),
        all_assertions_passed=True,
        limits="Local ASGI, real temporary SQLite and fixture permits/maps; injected same-day server minute 480. Technical evidence for SR.6, not human acceptance or multi-day deployment.")
    (out / "cancellation_observations.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    (out / "cancellation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    flat = [{key: value for key, value in row.items() if key not in ("calls", "flows")} for row in cases]
    with (out / "cancellation_cases.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0])); writer.writeheader(); writer.writerows(flat)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
