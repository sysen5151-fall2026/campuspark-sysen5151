"""F.8 Cancel Future Booking (SR.6), performed by C.5 Reservation Subsystem.

IO.25 is a confirmation reference and driver reference. IO.26 reports the result.
The trusted server clock is a control, not a field accepted from the driver.
The same-day pilot permits cancellation only before the booked start. The store
keeps the record and atomically changes its status; confirmed records alone hold capacity.
"""


def cancel_future_booking(cancellation_request: dict, *, current_minutes: int,
                          reservation_store) -> dict:
    """in: IO.25. control: server minute. out: IO.26. mechanism: C.5 SQLite store."""
    request = cancellation_request if isinstance(cancellation_request, dict) else {}
    reservation_id, driver_id = request.get("reservation_id"), request.get("driver_id")
    if (not isinstance(reservation_id, str) or not reservation_id.strip()
            or not isinstance(driver_id, str) or not driver_id.strip()
            or type(current_minutes) is not int or not 0 <= current_minutes < 1440):
        return {"accepted": False, "reason": "invalid_request", "reservation_id": None,
                "status": None, "released": False, "message": "A confirmation, driver ID and valid server time are required."}
    record, reason = reservation_store.cancel_future(reservation_id.strip().upper(), driver_id.strip(), current_minutes)
    messages = {
        "cancelled": "Your booking is cancelled. Its whole booked period is free again.",
        "already_cancelled": "This booking was already cancelled. No further change was made.",
        "not_found": "No booking with that confirmation number for that driver ID.",
        "already_started": "This booking has already started. It cannot be cancelled here.",
    }
    return {"accepted": reason in ("cancelled", "already_cancelled"), "reason": reason,
            "reservation_id": record["reservation_id"] if record else None,
            "status": record["status"] if record else None, "released": reason == "cancelled",
            "message": messages[reason]}
