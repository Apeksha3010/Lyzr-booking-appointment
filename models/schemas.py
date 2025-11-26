# Appointment Scheduling Agent Schemas
from typing import List, Optional

from pydantic import BaseModel


class Slot(BaseModel):
    start_time: str
    end_time: str
    available: bool


class AvailabilityResponse(BaseModel):
    date: str
    available_slots: List[Slot]


class Patient(BaseModel):
    name: str
    email: str
    phone: str


class BookingRequest(BaseModel):
    appointment_type: str
    date: str
    start_time: str
    patient: Patient
    reason: str


class BookingResponse(BaseModel):
    booking_id: str
    status: str
    confirmation_code: str
    details: dict


# Chat API Schemas
class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    response: str
