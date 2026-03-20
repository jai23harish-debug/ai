from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from server.database_manager import db_manager

router = APIRouter()


@router.post("/lead")
async def save_lead(request: Request):
    data = await request.json()
    session_id = data.get("session_id", "default")
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    email = (data.get("email") or "").strip()

    if not name or not phone:
        return JSONResponse({"error": "Name and phone are required"}, status_code=400)

    state = db_manager.get_session_state(session_id)
    intent = state.intent_state
    history = state.history
    summary = " | ".join(
        m["content"][:80] for m in history if m["role"] == "user"
    )[:400]

    lead_id = db_manager.save_lead(session_id, name, phone, email, intent, summary)
    return JSONResponse({"status": "ok", "id": lead_id})


