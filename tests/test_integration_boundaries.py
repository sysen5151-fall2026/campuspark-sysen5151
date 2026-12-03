"""Chapter 13 integration regressions. These are not stakeholder acceptance tests."""

import pytest
from fastapi.testclient import TestClient

from api import service
from api.main import app
from integrations.map import client as maps
from integrations.permit import client as permits
from functions.f5_recheck_and_record_reservation import recheck_and_record_reservation, ReservationStore


@pytest.fixture(autouse=True)
def isolated_database(tmp_path):
    service.reset(str(tmp_path / "integration.db"))
    yield
    service.reset(":memory:")


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as value:
        yield value


def trip(**changes):
    body = {"driver_id": "student01", "destination": "Duffield Hall",
            "arrival": "09:00", "hours": 2}
    body.update(changes)
    return body


@pytest.mark.parametrize("answer", [None, {}, {"status": "eligible", "driver_id": "student01"},
    {"status": "eligible", "driver_id": "student01", "permit": ""},
    {"status": "eligible", "driver_id": "visitor01", "permit": "student"}])
def test_incomplete_or_wrong_driver_permit_answer_fails_closed(client, monkeypatch, answer):
    monkeypatch.setattr(permits, "identity_and_permit_eligibility", lambda _: answer)
    for path, body in [("/api/options", trip()),
                       ("/api/reserve", trip(lot_id="forest-home"))]:
        response = client.post(path, json=body)
        assert response.status_code == 200
        assert "error" in response.json()
        assert "options" not in response.json() and "confirmation" not in response.json()
    assert service.records() == []


@pytest.mark.parametrize("failure", [TimeoutError, ConnectionError])
def test_permit_transport_failure_fails_closed(client, monkeypatch, failure):
    def fail(_):
        raise failure("injected permit transport failure")
    monkeypatch.setattr(permits, "identity_and_permit_eligibility", fail)
    for path, body in [("/api/options", trip()),
                       ("/api/reserve", trip(lot_id="forest-home"))]:
        response = client.post(path, json=body)
        assert response.status_code == 200
        assert "error" in response.json() and "confirmation" not in response.json()
    assert service.records() == []


@pytest.mark.parametrize("field", ["arrival", "hours"])
def test_missing_booking_period_is_rejected_before_permit_lookup(client, monkeypatch, field):
    calls = []
    monkeypatch.setattr(permits, "identity_and_permit_eligibility", lambda value: calls.append(value))
    body = trip(lot_id="forest-home")
    del body[field]
    assert client.post("/api/reserve", json=body).status_code == 422
    assert calls == [] and service.records() == []


def test_blank_destination_is_rejected_before_permit_lookup(client, monkeypatch):
    calls = []
    monkeypatch.setattr(permits, "identity_and_permit_eligibility", lambda value: calls.append(value))
    for path, body in [("/api/options", trip(destination="  ")),
                       ("/api/reserve", trip(destination="  ", lot_id="forest-home"))]:
        response = client.post(path, json=body)
        assert response.status_code == 200 and "destination" in response.json()["error"]
    assert calls == [] and service.records() == []


@pytest.mark.parametrize("failure", [TimeoutError, ConnectionError])
def test_map_transport_failure_returns_no_options_and_keeps_saved_booking(client, monkeypatch, failure):
    found = client.post("/api/options", json=trip()).json()
    booking = client.post("/api/reserve", json=trip(lot_id="forest-home",
        request_id="map-survival", search_id=found["search_id"])).json()
    def fail(_):
        raise failure("injected map transport failure")
    monkeypatch.setattr(maps, "locations_and_routes", fail)
    response = client.post("/api/options", json=trip())
    assert response.status_code == 200
    assert response.json()["options"] == [] and response.json()["reason"]
    saved = client.get("/api/reservations/" + booking["confirmation"],
                       params={"driver_id": "student01"}).json()
    assert saved == booking and len(service.records()) == 1


def test_map_failure_marks_guidance_unavailable_without_cancelling_booking(client, monkeypatch):
    answer = maps.locations_and_routes({"destination": "Duffield Hall"})
    answer["status"] = "failed"
    monkeypatch.setattr(maps, "locations_and_routes", lambda _: answer)
    found = client.post("/api/options", json=trip()).json()
    assert found["options"] and all(item["walk_minutes"] is None for item in found["options"])
    result = client.post("/api/reserve", json=trip(lot_id="forest-home",
                         search_id=found["search_id"], request_id="no-guidance")).json()
    assert result["confirmation"] and result["guidance"] is None and result["warning"]
    assert result["address"] != "unavailable" and len(service.records()) == 1


def test_cross_driver_request_id_replay_does_not_disclose_or_change_booking(client):
    found = client.post("/api/options", json=trip()).json()
    first = client.post("/api/reserve", json=trip(lot_id="forest-home",
        request_id="owner-request", search_id=found["search_id"])).json()
    other = client.post("/api/reserve", json=trip(driver_id="visitor01",
        lot_id="visitor-garage", request_id="owner-request")).json()
    assert "error" in other and "confirmation" not in other
    assert "Forest Home" not in str(other) and first["confirmation"] not in str(other)
    assert len(service.records()) == 1
    saved = client.get("/api/reservations/" + first["confirmation"],
                       params={"driver_id": "student01"}).json()
    assert saved == first


def test_same_driver_unchanged_retry_returns_the_first_booking_and_adds_no_hold(client):
    found = client.post("/api/options", json=trip()).json()
    body = trip(lot_id="forest-home", request_id="same", search_id=found["search_id"])
    first = client.post("/api/reserve", json=body).json()
    again = client.post("/api/reserve", json=body).json()
    assert again == first and first["confirmation"]
    assert len(service.records()) == 1
    after = client.post("/api/options", json=trip()).json()
    assert {o["lot_id"]: o["remaining"] for o in after["options"]}["forest-home"] == 14


@pytest.mark.parametrize("changes", [{"lot_id": "A-lot"}, {"arrival": "10:00"}, {"hours": 3},
                                     {"lot_id": "A-lot", "arrival": "13:00", "hours": 1}])
def test_same_driver_request_id_with_changed_lot_or_period_is_refused(client, changes):
    """ADR-0010: a request ID repeats one attempt. It cannot move the booking or stand for a new one."""
    first = client.post("/api/reserve", json=trip(lot_id="forest-home", request_id="one-attempt")).json()
    changed = dict(trip(lot_id="forest-home", request_id="one-attempt"), **changes)
    again = client.post("/api/reserve", json=changed).json()
    assert again.get("reason") == "changed_request" and "confirmation" not in again
    assert first["confirmation"] not in str(again) and "Forest Home" not in str(again)
    saved = service.records()
    assert len(saved) == 1 and saved[0]["status"] == "confirmed"
    assert (saved[0]["pool_id"], saved[0]["start"], saved[0]["end"]) == ("forest-home", 540, 660)
    kept = client.get("/api/reservations/" + first["confirmation"], params={"driver_id": "student01"}).json()
    assert kept == first
    after = client.post("/api/options", json=trip()).json()
    left = {o["lot_id"]: o["remaining"] for o in after["options"]}
    assert left["forest-home"] == 14 and left["A-lot"] == 40


def test_changed_details_do_not_revive_a_cancelled_request_id(client, monkeypatch):
    monkeypatch.setattr(service, "current_minutes", lambda: 0)
    first = client.post("/api/reserve", json=trip(lot_id="forest-home", request_id="gone")).json()
    done = client.post("/api/reservations/" + first["confirmation"] + "/cancel",
                       json={"driver_id": "student01"}).json()
    assert done["status"] == "cancelled"
    for body in (trip(lot_id="forest-home", request_id="gone"), trip(lot_id="A-lot", request_id="gone")):
        again = client.post("/api/reserve", json=body).json()
        assert again.get("reason") == "cancelled" and "confirmation" not in again
    assert [r["status"] for r in service.records()] == ["cancelled"]


def test_owner_retry_keeps_original_reservation_after_capacity_change(client):
    first = client.post("/api/reserve", json=trip(lot_id="forest-home", request_id="retry")).json()
    client.post("/api/admin/controls", json={"account": "admin01", "pool_id": "forest-home", "capacity": 0})
    again = client.post("/api/reserve", json=trip(lot_id="forest-home", request_id="retry")).json()
    assert again["confirmation"] == first["confirmation"]
    assert len(service.records()) == 1


@pytest.mark.parametrize("period", [{}, {"valid_from": 0}, {"valid_until": 1440},
    {"valid_from": 0, "valid_until": None}, {"valid_from": 0, "valid_until": 659},
    {"valid_from": 541, "valid_until": 1440}, {"valid_from": False, "valid_until": 1440},
    {"valid_from": 0, "valid_until": "1440"}, {"valid_from": 0, "valid_until": 1440.0}])
def test_permit_must_cover_whole_period_at_api_and_f5(client, monkeypatch, period):
    answer = {"driver_id": "student01", "status": "eligible", "permit": "student", **period}
    monkeypatch.setattr(permits, "identity_and_permit_eligibility", lambda _: answer)
    for path, body in [("/api/options", trip()),
                       ("/api/reserve", trip(lot_id="forest-home"))]:
        response = client.post(path, json=body)
        assert response.status_code == 200 and "error" in response.json()
    saved, refusal, records = recheck_and_record_reservation(
        {"request_id": "period-check", "driver_id": "student01", "pool_id": "forest-home",
         "start": 540, "end": 660}, eligibility=answer,
        approved_rules=service.approved_rules(), reservation_store=ReservationStore())
    assert saved is None and refusal is not None and records == []
    assert service.records() == []


def test_permit_exact_period_endpoints_allow_booking(client, monkeypatch):
    answer = {"driver_id": "student01", "status": "eligible", "permit": "student",
              "valid_from": 540, "valid_until": 660}
    monkeypatch.setattr(permits, "identity_and_permit_eligibility", lambda _: answer)
    assert client.post("/api/options", json=trip()).json()["options"]
    assert client.post("/api/reserve", json=trip(lot_id="forest-home")).json()["confirmation"]
