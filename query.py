from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse
import json
import asyncio
from pydantic import BaseModel
from typing import List, Optional, Dict
from services.intent_parser import parse_intent_advanced
from services.gap_analyzer import analyze_gaps
from services.live_price_service import search_products, filter_by_requirements
from ai.ollama import generate_rag_response
from models.decision_state import DecisionState

router = APIRouter()

class QueryRequest(BaseModel):
    query: str

from server.database_manager import db_manager

@router.get("/sessions")
async def get_sessions():
    return db_manager.get_all_sessions()

@router.get("/messages/{session_id}")
async def get_messages(session_id: str):
    state = db_manager.get_session_state(session_id)
    return {
        "history": state.history,
        "intent_state": state.intent_state,
        "intent_score": state.intent_score,
        "signals": state.signals
    }

@router.post("/api/chat")
@router.post("/chat")
@router.post("/query")
async def query_products(request: Request):
    data = await request.json()
    query_text = data.get("query") or data.get("message", "")
    session_id = data.get("session_id", "default")

    # Load session state
    state = db_manager.get_session_state(session_id)

    # Intent analysis
    new_state, new_score, signals = parse_intent_advanced(query_text, state.intent_score)
    state.intent_state = new_state
    state.intent_score = new_score
    for s in signals:
        if s not in state.signals:
            state.signals.append(s)

    # Maintain history
    state.history.append({"role": "user", "content": query_text})
    if len(state.history) > 10:
        state.history = state.history[-10:]

    history_str = "\n".join([f"{h['role']}: {h['content']}" for h in state.history[:-1]])
    intent_context = f"Internal State: {state.intent_state} (Confidence: {state.intent_score}%)"

    # Build a quick context from history only (no products yet) for the AI
    quick_context = "\n\n---\n\n".join(filter(None, [
        intent_context,
        f"Conversation History:\n{history_str}",
    ]))

    loop = asyncio.get_event_loop()

    # Run product search and AI response in parallel
    products, ai_reply = await asyncio.gather(
        loop.run_in_executor(None, lambda: search_products(query_text, max_results=60)),
        loop.run_in_executor(None, lambda: generate_rag_response(query_text, quick_context)),
    )

    # Save to history
    state.history.append({"role": "assistant", "content": ai_reply})
    db_manager.save_session_state(session_id, state)

    # Continual learning
    try:
        training_entry = {
            "instruction": "You are a Universal Product Expert. Help users find any product they need.",
            "input": query_text,
            "output": ai_reply,
        }
        with open("d:/SPD/data/finetune_data.jsonl", "a") as f:
            f.write(json.dumps(training_entry) + "\n")
    except Exception as e:
        print(f"Continual learning error: {e}")

    return JSONResponse({
        "reply": ai_reply,
        "products": products,
        "intent_state": state.intent_state,
        "intent_score": state.intent_score,
        "signals": state.signals,
    })


@router.post("/api/stream-chat")
async def stream_chat(request: Request):
    data = await request.json()
    query_text = data.get("query") or data.get("message", "")
    session_id = data.get("session_id", "default")

    async def event_generator():
        import re
        loop = asyncio.get_event_loop()

        def send(obj):
            return f"data: {json.dumps(obj)}\n\n"

        yield send({"step": "thinking", "msg": "Understanding your requirements..."})

        state = db_manager.get_session_state(session_id)
        new_state, new_score, signals = parse_intent_advanced(query_text, state.intent_score)
        state.intent_state = new_state
        state.intent_score = new_score
        for s in signals:
            if s not in state.signals:
                state.signals.append(s)
        state.history.append({"role": "user", "content": query_text})
        if len(state.history) > 10:
            state.history = state.history[-10:]

        # How many times has the user spoken?
        user_turns = len([m for m in state.history if m["role"] == "user"])

        # Scan everything the user has said so far
        all_user_text = " ".join(m["content"] for m in state.history if m["role"] == "user").lower()

        has_budget = bool(re.search(
            r'(?:rs\.?|₹|inr|under|below|around|budget)\s*[\d,]+|[\d,]+\s*(?:rs|₹|rupees|\bk\b)',
            all_user_text
        ))
        has_purpose = bool(re.search(
            r'office|home|gaming|dining|study|bedroom|outdoor|gym|work|school|travel|sports|casual|professional|personal|kitchen|living|garden',
            all_user_text
        ))

        # Search as soon as budget is given, or after 3 turns regardless
        should_search = has_budget or user_turns >= 3

        if not should_search:
            # Decide what to ask next and provide clickable options
            history_str = "\n".join(f"{h['role']}: {h['content']}" for h in state.history)

            if not has_purpose:
                missing = "their intended use or purpose (e.g. office, home, gaming, dining, travel)"
                # Detect product from first user message to give relevant purpose options
                first_msg = all_user_text
                if any(w in first_msg for w in ['chair', 'sofa', 'couch']):
                    options = ['Office/Work', 'Gaming', 'Home/Living room', 'Dining room', 'Study room']
                elif any(w in first_msg for w in ['phone', 'mobile', 'smartphone']):
                    options = ['Photography', 'Gaming', 'Business/Work', 'Everyday use', 'Budget']
                elif any(w in first_msg for w in ['laptop', 'notebook']):
                    options = ['Office/Work', 'Gaming', 'Study/College', 'Video editing', 'Casual use']
                elif any(w in first_msg for w in ['bag', 'backpack']):
                    options = ['Office/Work', 'Travel', 'College/School', 'Sports/Gym', 'Casual']
                elif any(w in first_msg for w in ['watch', 'smartwatch']):
                    options = ['Sports/Fitness', 'Everyday use', 'Business', 'Outdoor/Adventure']
                elif any(w in first_msg for w in ['headphone', 'earphone', 'earbud']):
                    options = ['Music', 'Gaming', 'Work calls', 'Sports/Gym', 'Travel']
                elif any(w in first_msg for w in ['bottle', 'flask']):
                    options = ['Office/Work', 'Sports/Gym', 'Travel', 'Home use']
                elif any(w in first_msg for w in ['shoe', 'sneaker']):
                    options = ['Running', 'Casual/Daily', 'Sports', 'Formal', 'Gym']
                else:
                    options = ['Office/Work', 'Home use', 'Gaming', 'Sports/Outdoor', 'Travel']
            else:
                missing = "their budget range (e.g. under ₹5000, around ₹10000)"
                options = ['Under ₹1,000', 'Under ₹5,000', '₹5,000 – ₹15,000', '₹15,000 – ₹30,000', 'Above ₹30,000']

            ask_context = (
                f"You are ETU, a friendly shopping assistant.\n"
                f"Conversation so far:\n{history_str}\n\n"
                f"Ask ONE short, friendly question about {missing}. "
                f"Do NOT list products or make recommendations yet. ONE question only."
            )

            ai_reply = await loop.run_in_executor(None, lambda: generate_rag_response(query_text, ask_context))
            state.history.append({"role": "assistant", "content": ai_reply})
            db_manager.save_session_state(session_id, state)

            show_cta = state.intent_state == "DECISION_READY"
            yield send({
                "step": "done",
                "reply": ai_reply,
                "products": [],
                "options": options,
                "intent_state": state.intent_state,
                "intent_score": state.intent_score,
                "signals": state.signals,
                "show_cta": show_cta,
            })
            return

        # Build a combined search query from all user messages
        combined_query = " ".join(m["content"] for m in state.history if m["role"] == "user")

        yield send({"step": "searching", "msg": "Searching Amazon, Flipkart, Meesho and 6 more stores..."})
        products = await loop.run_in_executor(None, lambda: search_products(combined_query, max_results=60))

        yield send({"step": "filtering", "msg": f"Found {len(products)} products — filtering to your requirements..."})
        filtered = filter_by_requirements(products, combined_query)

        yield send({"step": "responding", "msg": f"{len(filtered)} products matched — preparing your results..."})

        history_str = "\n".join(f"{h['role']}: {h['content']}" for h in state.history[:-1])
        product_context = ""
        if filtered:
            p_list = "\n".join(
                f"- {p['name']}: {p['pl'] or 'price not listed'}. Source: {p['source']}"
                for p in filtered[:10]
            )
            product_context = f"Matched products:\n{p_list}"

        context = "\n\n---\n\n".join(filter(None, [
            f"Internal State: {state.intent_state} (Confidence: {state.intent_score}%)",
            f"Conversation History:\n{history_str}",
            product_context,
        ]))

        ai_reply = await loop.run_in_executor(None, lambda: generate_rag_response(query_text, context))
        state.history.append({"role": "assistant", "content": ai_reply})
        db_manager.save_session_state(session_id, state)

        try:
            with open("d:/SPD/data/finetune_data.jsonl", "a") as f:
                f.write(json.dumps({"instruction": "You are a Universal Product Expert.", "input": query_text, "output": ai_reply}) + "\n")
        except Exception:
            pass

        show_cta = state.intent_state == "DECISION_READY"
        yield send({
            "step": "done",
            "reply": ai_reply,
            "products": filtered,
            "intent_state": state.intent_state,
            "intent_score": state.intent_score,
            "signals": state.signals,
            "show_cta": show_cta,
        })

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
