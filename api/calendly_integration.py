# Mock Calendly API endpoints
from fastapi import APIRouter
from datetime import datetime, timedelta

from models.schemas import (
    AvailabilityResponse,
    BookingRequest,
    BookingResponse,
    Patient,
    Slot,
)

router = APIRouter()

@router.get("/availability", response_model=AvailabilityResponse)
def get_availability(date: str, appointment_type: str):
    """Generate availability based on appointment type duration.
    Clinic hours: 09:00-17:00 local. Slots are non-overlapping blocks of the given duration.
    """
    DURATION_BY_TYPE = {
        "consultation": 30,
        "followup": 20,
        "physical": 45,
        "special": 60,
    }

    duration_min = DURATION_BY_TYPE.get(appointment_type.lower(), 30)

    # Build slots from 09:00 to 17:00
    start_dt = datetime.strptime(f"{date} 09:00", "%Y-%m-%d %H:%M")
    end_of_day = datetime.strptime(f"{date} 17:00", "%Y-%m-%d %H:%M")
    delta = timedelta(minutes=duration_min)

    slots = []
    cursor = start_dt
    # Simple rule: every other slot is unavailable to simulate conflicts
    idx = 0
    while cursor + delta <= end_of_day:
        slot_end = cursor + delta
        available = (idx % 2 == 0)  # alternate availability
        slots.append(
            {
                "start_time": cursor.strftime("%H:%M"),
                "end_time": slot_end.strftime("%H:%M"),
                "available": available,
            }
        )
        cursor = slot_end
        idx += 1

    return AvailabilityResponse(date=date, available_slots=slots)


@router.post("/book", response_model=BookingResponse)
def book_appointment(request: BookingRequest):
    # Compute end_time based on duration mapping
    DURATION_BY_TYPE = {
        "consultation": 30,
        "followup": 20,
        "physical": 45,
        "special": 60,
    }
    duration_min = DURATION_BY_TYPE.get(request.appointment_type.lower(), 30)
    try:
        start_dt = datetime.strptime(
            f"{request.date} {request.start_time}", "%Y-%m-%d %H:%M"
        )
        end_dt = start_dt + timedelta(minutes=duration_min)
        end_time = end_dt.strftime("%H:%M")
    except Exception:
        # Fallback if input format differs
        end_time = None

    # Return a static/dummy booking confirmation
    return BookingResponse(
        booking_id="APPT-2024-001",
        status="confirmed",
        confirmation_code="ABC123",
        details={
            "appointment_type": request.appointment_type,
            "date": request.date,
            "start_time": request.start_time,
            "end_time": end_time,
            "patient": request.patient.dict(),
            "reason": request.reason,
        },
    )


@router.post("/reschedule")
def reschedule_appointment(booking_id: str, new_date: str, new_start_time: str, appointment_type: str):
    """Mock reschedule: compute new end time and return updated details."""
    DURATION_BY_TYPE = {
        "consultation": 30,
        "followup": 20,
        "physical": 45,
        "special": 60,
    }
    duration_min = DURATION_BY_TYPE.get(appointment_type.lower(), 30)
    try:
        start_dt = datetime.strptime(
            f"{new_date} {new_start_time}", "%Y-%m-%d %H:%M"
        )
        end_dt = start_dt + timedelta(minutes=duration_min)
        end_time = end_dt.strftime("%H:%M")
    except Exception:
        end_time = None

    return {
        "booking_id": booking_id,
        "status": "rescheduled",
        "details": {
            "date": new_date,
            "start_time": new_start_time,
            "end_time": end_time,
            "appointment_type": appointment_type,
        },
    }


@router.post("/cancel")
def cancel_appointment(booking_id: str, reason: str | None = None):
    """Mock cancel: return cancelled status."""
    return {
        "booking_id": booking_id,
        "status": "cancelled",
        "message": "Appointment cancelled",
        "reason": reason,
    }
