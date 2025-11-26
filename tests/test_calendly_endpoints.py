from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.calendly_integration import router as calendly_router

app = FastAPI()
app.include_router(calendly_router, prefix="/api/calendly")
client = TestClient(app)


def test_availability_consultation_duration():
    resp = client.get("/api/calendly/availability", params={"date": "2025-11-27", "appointment_type": "consultation"})
    assert resp.status_code == 200
    data = resp.json()
    slots = data["available_slots"]
    # Check first available slot is 30 minutes long
    first = next(s for s in slots if s["available"])  # should exist
    assert first["start_time"] == "09:00"
    assert first["end_time"] == "09:30"


def test_book_includes_end_time():
    payload = {
        "appointment_type": "followup",
        "patient": {"name": "Test User", "email": "t@example.com", "phone": "123"},
        "date": "2025-11-27",
        "start_time": "10:00",
        "reason": "Routine followup",
    }
    resp = client.post("/api/calendly/book", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "confirmed"
    assert data["details"]["end_time"] == "10:20"  # followup is 20 mins


def test_reschedule_returns_new_end():
    params = {
        "booking_id": "APPT-2024-001",
        "new_date": "2025-11-28",
        "new_start_time": "11:00",
        "appointment_type": "physical",
    }
    resp = client.post("/api/calendly/reschedule", params=params)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "rescheduled"
    assert data["details"]["end_time"] == "11:45"  # physical is 45 mins


def test_cancel_returns_status():
    params = {"booking_id": "APPT-2024-001", "reason": "not needed"}
    resp = client.post("/api/calendly/cancel", params=params)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "cancelled"
    assert data["reason"] == "not needed"
