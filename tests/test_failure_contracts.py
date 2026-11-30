"""Check second-level flow boundaries with real refusal values and a real SQLite store."""
import pytest
from tools.check_ch13_failure_contracts import CASES, contract_schemas, run_case
from tools.check_ch13_integration import validate


@pytest.mark.parametrize("case", CASES)
def test_real_refusal_and_screened_request_boundaries(case, tmp_path):
    assert run_case(case, tmp_path)["passed"]


@pytest.mark.parametrize("schema,value", [
    ("ScreenedBookingRequest", {"request_id": "", "driver_id": "student01", "pool_id": "P-NORTH", "start": 0, "end": 1}),
    ("BookingRefusalReason", {"request_id": "request-1", "reason": "unexpected"}),
    ("BookingRefusalNotice", {"reason": "pool_full"}),
])
def test_schema_check_rejects_empty_identifier_bad_reason_and_missing_message(schema, value):
    schemas = contract_schemas()
    with pytest.raises(AssertionError):
        validate(value, schemas[schema], schemas)
