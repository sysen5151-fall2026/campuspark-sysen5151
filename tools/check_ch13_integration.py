"""Record real local ASGI integration checks with isolated SQLite data.

Run: python tools/check_ch13_integration.py --out evidence/ch13
This is a local fixture check. It does not prove live permit/map, browser, AI, or field acceptance.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import csv
import importlib
import inspect
import json
import math
from pathlib import Path
import platform
import re
import statistics
import sys
import tempfile
import threading
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
import yaml
from api import service
from api.main import app
from integrations.map import client as maps
from integrations.permit import client as permits


def validate(value, schema, schemas, path="value"):
    if "$ref" in schema:
        return validate(value, schemas[schema["$ref"].split("/")[-1]], schemas, path)
    if value is None and schema.get("nullable"):
        return
    kind = schema.get("type")
    checks = {"object": isinstance(value, dict), "array": isinstance(value, list),
              "string": isinstance(value, str), "integer": type(value) is int,
              "boolean": type(value) is bool, "number": type(value) in (int, float)}
    assert checks.get(kind, True), f"{path}: expected {kind}, got {type(value).__name__}"
    if "enum" in schema:
        assert value in schema["enum"], (path, value)
    if "minimum" in schema:
        assert value >= schema["minimum"], (path, value)
    if "maximum" in schema:
        assert value <= schema["maximum"], (path, value)
    if "pattern" in schema:
        assert re.search(schema["pattern"], value), (path, value)
    if "minLength" in schema:
        assert len(value) >= schema["minLength"], (path, value)
    if "maxLength" in schema:
        assert len(value) <= schema["maxLength"], (path, value)
    if kind == "object":
        assert set(schema.get("required", [])) <= set(value), f"{path}: missing required fields"
        for name, item in value.items():
            child = schema.get("properties", {}).get(name)
            if child is not None:
                validate(item, child, schemas, path + "." + name)
            elif isinstance(schema.get("additionalProperties"), dict):
                validate(item, schema["additionalProperties"], schemas, path + "." + name)
            else:
                assert schema.get("additionalProperties") is not False, (path, name)
    elif kind == "array":
        for index, item in enumerate(value):
            validate(item, schema["items"], schemas, f"{path}[{index}]")


def trip(**changes):
    body = dict(driver_id="student01", destination="Duffield Hall", arrival="09:00", hours=2)
    body.update(changes)
    return body


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    observations, internal, cases = [], [], []
    guard = threading.Lock()
    contract = yaml.safe_load((ROOT / "contracts/api-v1.yaml").read_text())
    schemas = contract["components"]["schemas"]

    def call(client, label, method, path, **kwargs):
        before = time.perf_counter_ns()
        response = client.request(method, path, **kwargs)
        elapsed = (time.perf_counter_ns() - before) / 1e6
        assert response.status_code == 200, (label, response.status_code, response.text)
        value = response.json()
        with guard:
            observations.append(dict(label=label, method=method, path=path, ms=elapsed,
                                     status=response.status_code, response=value))
        return value

    def observe(fn, operation):
        input_schema = operation["requestBody"]["content"]["application/json"]["schema"]
        output_schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
        def wrapped(*args, **kwargs):
            bound = inspect.signature(fn).bind(*args, **kwargs).arguments
            data = {key: value for key, value in bound.items() if key in input_schema["properties"]}
            validate(data, input_schema, schemas)
            before = time.perf_counter_ns()
            result = fn(*args, **kwargs)
            ms = (time.perf_counter_ns() - before) / 1e6
            body = dict(zip(output_schema["required"], result)) if isinstance(result, tuple) else result
            validate(body, output_schema, schemas)
            internal.append(dict(function=operation["x-function"], operation=operation["operationId"],
                                 ms=ms, input=data, output=body, format_pass=True))
            return result
        return wrapped

    with tempfile.TemporaryDirectory(prefix="campuspark-ch13-", ignore_cleanup_errors=True) as folder, TestClient(app) as client:
        # The 30 ordered threads each cross the permit, map, internal, database and staff paths.
        with ExitStack() as stack:
            for operation in (item["post"] for item in contract["paths"].values()):
                module = importlib.import_module(operation["x-module"][:-3].replace("/", "."))
                name = re.sub(r"(?<!^)(?=[A-Z])", "_", operation["operationId"]).lower()
                target = importlib.import_module("functions.f5_recheck_and_record_reservation") if name == "commit_capacity_hold" else service
                stack.enter_context(patch.object(target, name, observe(getattr(module, name), operation)))
            for run in range(30):
                service.reset(str(Path(folder) / f"thread-{run}.db"))
                found = call(client, "options", "POST", "/api/options", json=trip())
                assert [item["lot_id"] for item in found["options"]] == ["forest-home", "A-lot"]
                assert [item["walk_minutes"] for item in found["options"]] == [11, 14]
                booking = call(client, "reserve", "POST", "/api/reserve", json=trip(
                    lot_id="forest-home", request_id=f"thread-{run}", search_id=found["search_id"]))
                assert booking["start"] == "09:00" and booking["end"] == "11:00" and booking["guidance"]
                saved = call(client, "retrieve", "GET", "/api/reservations/" + booking["confirmation"],
                             params={"driver_id": "student01"})
                assert saved == booking and len(service.records()) == 1
                changed = call(client, "admin", "POST", "/api/admin/controls", json={
                    "account": "admin01", "pool_id": "forest-home", "add_closure": {"start": "09:00", "end": "11:00"}})
                assert changed["accepted"]
                assert len(changed["affected"]) == 1

        # Error checks record the whole response; no success is inferred from HTTP 200 alone.
        for answer in [None, {}, {"driver_id": "student01", "status": "eligible", "permit": "student"},
                       {"driver_id": "student01", "status": "eligible", "permit": "student", "valid_from": 0, "valid_until": 600}]:
            service.reset(":memory:")
            with patch.object(permits, "identity_and_permit_eligibility", return_value=answer):
                result = call(client, "permit_missing_or_expired", "POST", "/api/reserve", json=trip(lot_id="forest-home"))
                assert "error" in result and not service.records()
            cases.append(dict(case="permit_missing_or_expired", input=answer, result=result, passed=True))
        for exception in (TimeoutError, ConnectionError):
            with patch.object(permits, "identity_and_permit_eligibility", side_effect=exception("injected")):
                result = call(client, "permit_transport_failure", "POST", "/api/reserve", json=trip(lot_id="forest-home"))
                assert "error" in result and not service.records()
            with patch.object(maps, "locations_and_routes", side_effect=exception("injected")):
                result = call(client, "map_transport_failure", "POST", "/api/options", json=trip())
                assert result["options"] == [] and result["reason"]
            cases.append(dict(case=exception.__name__, passed=True))

        # Separate burst loads: 100 different requests for one place, then 100 retries of one ID.
        burst_results = []
        for label, repeated in [("last_place_100", False), ("same_request_100", True)]:
            path = str(Path(folder) / (label + ".db"))
            service.reset(path)
            client.post("/api/admin/controls", json={"account": "admin01", "pool_id": "forest-home", "capacity": 1})
            def send(index):
                return call(client, label, "POST", "/api/reserve", json=trip(lot_id="forest-home",
                    request_id="shared" if repeated else f"distinct-{index}"))
            began = time.perf_counter()
            with ThreadPoolExecutor(max_workers=20) as pool:
                replies = list(pool.map(send, range(100)))
            elapsed = time.perf_counter() - began
            confirmed = [value["confirmation"] for value in replies if "confirmation" in value]
            refused = [value for value in replies if value.get("reason") == "pool_full"]
            assert len(service.records()) == 1
            assert len(confirmed) == (100 if repeated else 1)
            assert len(refused) == (0 if repeated else 99)
            assert len(set(confirmed)) == 1
            service.reset(path)
            assert len(service.records()) == 1
            burst_results.append(dict(label=label, requests=100, max_workers=20, seconds=elapsed,
                confirmations=len(confirmed), refusals=len(refused), distinct_confirmations=len(set(confirmed)),
                saved_rows_after_reopen=len(service.records()), passed=True))
        service.reset(":memory:")

    timing = []
    for label in sorted({item["label"] for item in observations}):
        times = sorted(item["ms"] for item in observations if item["label"] == label)
        timing.append(dict(path=label, count=len(times), min_ms=min(times), mean_ms=statistics.mean(times),
                           p95_ms=times[math.ceil(len(times)*.95)-1], max_ms=max(times)))
    for function in sorted({item["function"] for item in internal}):
        times = sorted(item["ms"] for item in internal if item["function"] == function)
        timing.append(dict(path=function, count=len(times), min_ms=min(times), mean_ms=statistics.mean(times),
                           p95_ms=times[math.ceil(len(times)*.95)-1], max_ms=max(times)))
    with (out / "http_timing.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(timing[0])); writer.writeheader(); writer.writerows(timing)
    (out / "http_observations.json").write_text(json.dumps(observations, indent=2), encoding="utf-8")
    (out / "internal_contract_observations.json").write_text(json.dumps(internal, indent=2), encoding="utf-8")
    summary = dict(python=sys.version, platform=platform.platform(), contract_version=contract["info"]["version"],
        normal_threads=30, http_requests=len(observations), format_checked_function_calls=len(internal),
        distinct_operations=len({item["operation"] for item in internal}), bursts=burst_results,
        fault_cases=cases, all_assertions_passed=True,
        limits="Local ASGI transport; local fixture adapters; no real network latency, browser render, live identity or AI. Same machine, fresh venv and temporary databases.")
    (out / "integration_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
