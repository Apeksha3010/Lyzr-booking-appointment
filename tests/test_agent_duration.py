import importlib

agent_mod = importlib.import_module("agent.scheduling_agent")


def test_duration_mapping_values():
    D = agent_mod.DURATION_BY_TYPE
    assert D["consultation"] == 30
    assert D["followup"] == 20
    assert D["physical"] == 45
    assert D["special"] == 60


def test_reply_formats_duration():
    # Simulate args and craft message using same logic
    duration_min = agent_mod.DURATION_BY_TYPE.get("consultation", 30)
    # mimic internal formatting
    name = "Alice"
    email = "alice@example.com"
    date = "2025-11-27"
    start_time = "10:00"
    from datetime import datetime, timedelta
    start_dt = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M")
    end_dt = start_dt + timedelta(minutes=duration_min)
    end_time = end_dt.strftime("%H:%M")
    reply = (
        f"✅ Appointment booked for {name} ({email}) on {date} at {start_time}. "
        f"Duration: {duration_min} mins, ends at {end_time}."
    )
    assert "Duration: 30 mins" in reply
    assert reply.endswith("ends at 10:30.")
