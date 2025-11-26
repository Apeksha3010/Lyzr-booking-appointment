import json
import os
import httpx
from openai import OpenAI
from dotenv import load_dotenv
from agent.prompts import SYSTEM_PROMPT
from rag.faq_rag import retrieve_insurance_info

load_dotenv()

BOOKING_API_URL = "http://localhost:8000/api/calendly/book"
AVAILABLE_SLOT_URL = "http://localhost:8000/api/calendly/availability"
RESCHEDULE_API_URL = "http://localhost:8000/api/calendly/reschedule"
CANCEL_API_URL = "http://localhost:8000/api/calendly/cancel"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
user_sessions = {}


async def book_appointment(
    appointment_type, date, start_time, reason, name, email, phone
):
    patient = {"name": name, "email": email, "phone": phone}
    payload = {
        "appointment_type": appointment_type,
        "patient": patient,
        "date": date,
        "start_time": start_time,
        "reason": reason,
    }
    async with httpx.AsyncClient() as client_:
        header = {"Authorization": "Bearer hhvjgvg", "Content-Type": "application/json"}
        response = await client_.post(
            BOOKING_API_URL,
            data=json.dumps(payload),
            headers=header,
        )
        return response.json()


# Duration mapping used by agent for messaging context
DURATION_BY_TYPE = {
    "consultation": 30,
    "followup": 20,
    "physical": 45,
    "special": 60,
}

async def get_available_slots(date_param, appointment_type):
    params = {"date": date_param, "appointment_type": appointment_type}
    async with httpx.AsyncClient() as client_:
        header = {"Authorization": "Bearer hhvjgvg", "Content-Type": "application/json"}
        response = await client_.get(
            AVAILABLE_SLOT_URL,
            params=params,
            headers=header,
        )
        return response.json()


async def reschedule_appointment(booking_id, new_date, new_start_time, appointment_type):
    payload = {
        "booking_id": booking_id,
        "new_date": new_date,
        "new_start_time": new_start_time,
        "appointment_type": appointment_type,
    }
    async with httpx.AsyncClient() as client_:
        header = {"Authorization": "Bearer hhvjgvg", "Content-Type": "application/json"}
        response = await client_.post(
            RESCHEDULE_API_URL,
            params=payload,
            headers=header,
        )
        return response.json()


async def cancel_appointment(booking_id, reason=None):
    params = {"booking_id": booking_id}
    if reason:
        params["reason"] = reason
    async with httpx.AsyncClient() as client_:
        header = {"Authorization": "Bearer hhvjgvg", "Content-Type": "application/json"}
        response = await client_.post(
            CANCEL_API_URL,
            params=params,
            headers=header,
        )
        return response.json()


async def agentchat(session_id, user_message):
    if session_id not in user_sessions:
        user_sessions[session_id] = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            }
        ]

    messages = user_sessions[session_id]
    messages.append({"role": "user", "content": user_message})

    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=messages,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "book_appointment",
                    "description": "Book an appointment for the user",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "email": {"type": "string"},
                            "date": {"type": "string"},
                            "start_time": {
                                "type": "string",
                                "format": "date-time",
                                "description": "Start time of the appointment in ISO 8601 format, e.g., 2025-11-10T17:21:52.019000Z",
                            },
                            "appointment_type": {
                                "type": "string",
                                "description": "consultation | followup | physical | special",
                            },
                            "duration_minutes": {
                                "type": "integer",
                                "description": "Duration of the appointment in minutes computed from type.",
                            },
                            "reason": {"type": "string"},
                            "phone": {"type": "string"},
                        },
                        "required": [
                            "appointment_type",
                            "date",
                            "start_time",
                            "reason",
                            "name",
                            "email",
                            "phone",
                        ],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_available_slots",
                    "description": "Fetch available slots for the clinic",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "date_param": {"type": "string"},
                            "appointment_type": {"type": "string"},
                        },
                        "required": ["date_param", "appointment_type"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "retrieve_insurance_info",
                    "description": "Search insurance and policy database for relevant information",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "reschedule_appointment",
                    "description": "Reschedule an existing appointment",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "booking_id": {"type": "string"},
                            "new_date": {"type": "string"},
                            "new_start_time": {"type": "string"},
                            "appointment_type": {"type": "string"},
                        },
                        "required": ["booking_id", "new_date", "new_start_time", "appointment_type"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "cancel_appointment",
                    "description": "Cancel an existing appointment",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "booking_id": {"type": "string"},
                            "reason": {"type": "string"},
                        },
                        "required": ["booking_id"],
                    },
                },
            },
        ],
    )
    msg = completion.choices[0].message
    messages.append(msg)
    if msg.tool_calls:
        for tool_call in msg.tool_calls:
            func_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            tool_call_id = tool_call.id
            if func_name == "book_appointment":
                result = await book_appointment(
                    name=args["name"],
                    email=args["email"],
                    date=args["date"],
                    start_time=args["start_time"],
                    appointment_type=args["appointment_type"],
                    phone=args["phone"],
                    reason=args["reason"],
                )
                # Compute duration context for reply
                duration_min = DURATION_BY_TYPE.get(args["appointment_type"].lower(), 30)
                end_time = None
                try:
                    # Expect HH:MM in start_time for mock API; if ISO, parse accordingly
                    # Here we extract time portion safely
                    start_str = args["start_time"]
                    if "T" in start_str:
                        # ISO format
                        dt = start_str.split("T")
                        time_part = dt[1][:5]
                    else:
                        time_part = start_str
                    # Compute end time for message only
                    from datetime import datetime, timedelta
                    start_dt = datetime.strptime(f"{args['date']} {time_part}", "%Y-%m-%d %H:%M")
                    end_dt = start_dt + timedelta(minutes=duration_min)
                    end_time = end_dt.strftime("%H:%M")
                except Exception:
                    pass

                reply = (
                    f"✅ Appointment booked for {args['name']} ({args['email']}) on {args['date']} at {args['start_time']}. "
                    f"Duration: {duration_min} mins" + (f", ends at {end_time}." if end_time else ".")
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "content": reply,
                    }
                )
            elif func_name == "get_available_slots":
                slots = await get_available_slots(args["date_param"], args["appointment_type"])
                duration_min = DURATION_BY_TYPE.get(args["appointment_type"].lower(), 30)
                available_slots = [
                    f"{s['start_time']} - {s['end_time']}"
                    for s in slots.get("available_slots", [])
                    if s.get("available")
                ]
                reply = (
                    f"Here are {duration_min}-minute slots for {args['date_param']}: {', '.join(available_slots)}. Please choose one."
                    if available_slots else "No available slots for the selected date."
                )
                messages.append(
                    {"role": "tool", "tool_call_id": tool_call_id, "content": reply}
                )
                messages.append({"role": "assistant", "content": reply})
                return {"response": reply}
            elif func_name == "retrieve_insurance_info":
                reply = retrieve_insurance_info(args["query"])
                messages.append(
                    {"role": "tool", "tool_call_id": tool_call_id, "content": reply}
                )
            elif func_name == "reschedule_appointment":
                result = await reschedule_appointment(
                    booking_id=args["booking_id"],
                    new_date=args["new_date"],
                    new_start_time=args["new_start_time"],
                    appointment_type=args["appointment_type"],
                )
                reply = (
                    f"🔄 Appointment {args['booking_id']} rescheduled to {args['new_date']} at {args['new_start_time']}. "
                    f"New end: {result.get('details', {}).get('end_time')}"
                )
                messages.append(
                    {"role": "tool", "tool_call_id": tool_call_id, "content": reply}
                )
            elif func_name == "cancel_appointment":
                result = await cancel_appointment(
                    booking_id=args["booking_id"],
                    reason=args.get("reason"),
                )
                reply = f"❌ Appointment {args['booking_id']} cancelled."
                if args.get("reason"):
                    reply += f" Reason: {args['reason']}."
                messages.append(
                    {"role": "tool", "tool_call_id": tool_call_id, "content": reply}
                )
        # Second LLM call to continue the conversation after tool use
        second_response = client.chat.completions.create(
            model="gpt-4.1-mini", messages=messages
        )
        assistant_reply = second_response.choices[0].message.content
        return {"response": assistant_reply}

    return {"response": msg.content}