from fastapi import APIRouter, Request, Query
from fastapi.responses import JSONResponse
from server.database_manager import db_manager
from datetime import date, timedelta
import re

router = APIRouter()

# Business hours: 9 AM – 6 PM, every hour
_SLOTS = [
    "9:00 AM", "10:00 AM", "11:00 AM",
    "12:00 PM", "1:00 PM", "2:00 PM",
    "3:00 PM", "4:00 PM", "5:00 PM",
]


@router.get("/available-slots")
async def available_slots(selected_date: str = Query(...)):
    """Return available time slots for a given date (YYYY-MM-DD)."""
    try:
        d = date.fromisoformat(selected_date)
    except ValueError:
        return JSONResponse({"error": "Invalid date format"}, status_code=400)

    # No slots on weekends
    if d.weekday() >= 5:
        return {"date": selected_date, "slots": []}

    # No slots for past dates
    if d < date.today():
        return {"date": selected_date, "slots": []}

    return {"date": selected_date, "slots": _SLOTS}


@router.post("/schedule")
async def book_meeting(request: Request):
    data = await request.json()
    session_id = data.get("session_id", "default")
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()
    selected_date = (data.get("selected_date") or "").strip()
    selected_time = (data.get("selected_time") or "").strip()

    if not name or not selected_date or not selected_time:
        return JSONResponse({"error": "Name, date and time are required"}, status_code=400)

    # Build product context from session history
    state = db_manager.get_session_state(session_id)
    product_context = " | ".join(
        m["content"][:60] for m in state.history if m["role"] == "user"
    )[:300]

    meeting_id = db_manager.save_meeting(
        session_id, name, email, phone,
        selected_date, selected_time, product_context
    )
    return JSONResponse({"status": "ok", "id": meeting_id,
                         "date": selected_date, "time": selected_time})


