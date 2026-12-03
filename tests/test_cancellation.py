"""SR.6 technical verification; the separate stakeholder acceptance suite is unchanged."""
from concurrent.futures import ThreadPoolExecutor
import sqlite3
from threading import Barrier
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from api import service
from api.main import app
from data.reservation_db import SqliteReservationStore, SCHEMA
from functions.f8_cancel_future_booking import cancel_future_booking
from functions.f5_recheck_and_record_reservation import recheck_and_record_reservation
from tools.check_ch13_cancellation import run_release_case

REQUEST = dict(request_id="original", driver_id="student01", pool_id="forest-home", start=600, end=660)
ELIGIBILITY = dict(driver_id="student01", status="eligible", permit="student", valid_from=0, valid_until=1440)
RULES = {"version": 1, "pools": {"forest-home": {"name": "Forest Home Drive", "capacity": 1, "permits": ["student"], "closures": []}}}


def book(store, request=REQUEST):
    return recheck_and_record_reservation(dict(request), eligibility=ELIGIBILITY, approved_rules=RULES, reservation_store=store)


def cancel(store, reservation_id="RES-00001", driver_id="student01", now=480):
    return cancel_future_booking(dict(reservation_id=reservation_id, driver_id=driver_id), current_minutes=now, reservation_store=store)


@pytest.mark.parametrize("index", range(20))
def test_SR_6_twenty_future_full_and_partial_overlap_releases(index, tmp_path):
    assert run_release_case(index, tmp_path)["passed"]


def test_wrong_driver_and_unknown_reference_return_same_result_without_change(tmp_path):
    store = SqliteReservationStore(tmp_path / "privacy.db")
    try:
        saved, _, _ = book(store)
        wrong = cancel(store, driver_id="staff01")
        missing = cancel(store, reservation_id="RES-99999")
        assert wrong == missing and wrong["reason"] == "not_found"
        assert wrong["reservation_id"] is None and wrong["status"] is None
        assert store.all() == [saved]
    finally:
        store.close()


@pytest.mark.parametrize("now", [600, 601, 660])
def test_started_or_finished_booking_cannot_be_cancelled(now, tmp_path):
    store = SqliteReservationStore(tmp_path / "started.db")
    try:
        saved, _, _ = book(store)
        result = cancel(store, now=now)
        assert not result["accepted"] and result["reason"] == "already_started"
        assert not result["released"] and store.all() == [saved]
    finally:
        store.close()


def test_last_minute_before_start_and_reopened_repeat_are_idempotent(tmp_path):
    path = tmp_path / "repeat.db"
    store = SqliteReservationStore(path)
    saved, _, _ = book(store)
    assert cancel(store, now=599)["released"]
    cancelled = dict(saved, status="cancelled")
    store.close()
    store = SqliteReservationStore(path)
    try:
        result = cancel(store, now=700)
        assert result["accepted"] and result["reason"] == "already_cancelled" and not result["released"]
        assert store.all() == [cancelled]
        replay, refusal, _ = book(store)
        assert replay is None and "cancelled" in refusal["message"]
        replacement, refusal, _ = book(store, dict(REQUEST, request_id="new"))
        assert replacement["reservation_id"] == "RES-00002" and refusal is None
    finally:
        store.close()


def test_old_database_migration_preserves_every_field_and_unique_request(tmp_path):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA.read_text().replace("'confirmed', 'cancelled'", "'confirmed'"))
        db.execute('INSERT INTO reservations VALUES (?, ?, ?, ?, ?, ?, ?)',
                   ("RES-00001", "original", "student01", "forest-home", 600, 660, "confirmed"))
    store = SqliteReservationStore(path)
    try:
        assert store.all() == [dict(reservation_id="RES-00001", **REQUEST, status="confirmed")]
        assert cancel(store)["released"]
        with pytest.raises(sqlite3.IntegrityError):
            store.save(REQUEST)
        assert store.all()[0]["status"] == "cancelled"
    finally:
        store.close()


@pytest.mark.parametrize("change", [{"driver_id": ""}, {"reservation_id": ""}, {"now": True}, {"now": -1}, {"now": 1440}])
def test_invalid_reference_or_clock_does_not_release(change, tmp_path):
    store = SqliteReservationStore(tmp_path / "invalid.db")
    try:
        saved, _, _ = book(store)
        result = cancel(store, **change)
        assert result["reason"] == "invalid_request" and not result["released"]
        assert store.all() == [saved]
    finally:
        store.close()


def test_http_client_cannot_supply_an_earlier_clock():
    service.reset(":memory:")
    try:
        with TestClient(app) as client, patch.object(service, "current_minutes", return_value=600):
            body = dict(driver_id="student01", destination="Duffield Hall", arrival="10:00", hours=1, lot_id="forest-home")
            saved = client.post("/api/reserve", json=body).json()
            result = client.post(f"/api/reservations/{saved['confirmation']}/cancel", json={"driver_id": "student01", "current_minutes": 480})
            assert result.status_code == 422
            assert service.records()[0]["status"] == "confirmed"
    finally:
        service.reset(":memory:")


def test_concurrent_cancellation_and_booking_never_leave_two_active_holds(tmp_path):
    path = tmp_path / "race.db"
    seed = SqliteReservationStore(path)
    saved, _, _ = book(seed)
    seed.close()
    stores = [SqliteReservationStore(path) for _ in range(10)]
    gate = Barrier(10)
    def compete(index):
        gate.wait()
        if index < 5:
            return "cancel", cancel(stores[index], reservation_id=saved["reservation_id"])
        return "book", book(stores[index], dict(REQUEST, request_id=f"contender-{index}"))
    try:
        with ThreadPoolExecutor(max_workers=10) as workers:
            outcomes = list(workers.map(compete, range(10)))
        cancellations = [value for kind, value in outcomes if kind == "cancel"]
        assert all(value["accepted"] for value in cancellations)
        assert sum(value["released"] for value in cancellations) == 1
        active = [row for row in stores[0].all() if row["status"] == "confirmed"]
        assert len(active) <= 1
        if not active:
            record, refusal, _ = book(stores[0], dict(REQUEST, request_id="after-race"))
            assert record is not None and refusal is None
        rows = stores[0].all()
        assert sum(row["status"] == "confirmed" for row in rows) == 1
        assert sum(row["status"] == "cancelled" for row in rows) == 1
    finally:
        for store in stores:
            store.close()


def test_staff_report_excludes_cancelled_records():
    service.reset(":memory:")
    try:
        with TestClient(app) as client, patch.object(service, "current_minutes", return_value=480):
            saved = client.post("/api/reserve", json=dict(driver_id="student01", destination="Duffield Hall", arrival="10:00", hours=1, lot_id="forest-home")).json()
            assert client.post(f"/api/reservations/{saved['confirmation']}/cancel", json={"driver_id": "student01"}).json()["accepted"]
            report = client.post("/api/admin/controls", json={"account": "admin01", "pool_id": "forest-home", "add_closure": {"start": "10:00", "end": "11:00"}}).json()
            assert report["confirmed_count"] == 0 and report["affected"] == []
    finally:
        service.reset(":memory:")
