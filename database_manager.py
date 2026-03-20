import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import List, Dict, Optional
from models.decision_state import DecisionState

# Configuration
DB_PATH = "d:/SPD/data/chat_history.db"

class DatabaseManager:
    def __init__(self):
        self._init_db()

    def _init_db(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                state_json TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                name TEXT,
                phone TEXT,
                email TEXT,
                intent TEXT,
                conversation_summary TEXT,
                created_at TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                name TEXT,
                email TEXT,
                phone TEXT,
                selected_date TEXT,
                selected_time TEXT,
                product_context TEXT,
                created_at TEXT
            )
        """)
        conn.commit()
        conn.close()

    def get_session_state(self, session_id: str) -> DecisionState:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT state_json FROM sessions WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            data = json.loads(row[0])
            state = DecisionState()
            state.intent_state = data.get("intent_state", "EXPLORING")
            state.intent_score = data.get("intent_score", 0)
            state.signals = data.get("signals", [])
            state.history = data.get("history", [])
            state.category = data.get("category")
            return state
        return DecisionState()

    def save_session_state(self, session_id: str, state: DecisionState):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        state_data = {
            "intent_state": state.intent_state,
            "intent_score": state.intent_score,
            "signals": state.signals,
            "history": state.history,
            "category": state.category
        }
        cursor.execute("""
            INSERT OR REPLACE INTO sessions (session_id, state_json)
            VALUES (?, ?)
        """, (session_id, json.dumps(state_data)))
        conn.commit()
        conn.close()

    def get_session_history(self, session_id: str) -> List[Dict]:
        state = self.get_session_state(session_id)
        return state.history

    def get_all_sessions(self) -> List[Dict]:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT session_id, state_json FROM sessions ORDER BY rowid DESC")
        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            data = json.loads(row[1])
            # Use the first user message as title
            title = "New Chat"
            for msg in data.get("history", []):
                if msg["role"] == "user":
                    title = msg["content"][:30] + "..."
                    break
            results.append({"id": row[0], "title": title})
        return results

    def save_lead(self, session_id: str, name: str, phone: str, email: str, intent: str, summary: str) -> int:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO leads (session_id, name, phone, email, intent, conversation_summary, created_at) VALUES (?,?,?,?,?,?,?)",
            (session_id, name, phone, email, intent, summary, datetime.now(timezone.utc).isoformat())
        )
        lead_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return lead_id

    def save_meeting(self, session_id: str, name: str, email: str, phone: str,
                     date: str, time: str, product_context: str) -> int:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO meetings (session_id, name, email, phone, selected_date, selected_time, product_context, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (session_id, name, email, phone, date, time, product_context, datetime.now(timezone.utc).isoformat())
        )
        meeting_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return meeting_id

    def get_leads(self) -> List[Dict]:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id,session_id,name,phone,email,intent,conversation_summary,created_at FROM leads ORDER BY id DESC")
        rows = cursor.fetchall()
        conn.close()
        return [{"id": r[0], "session_id": r[1], "name": r[2], "phone": r[3],
                 "email": r[4], "intent": r[5], "summary": r[6], "created_at": r[7]} for r in rows]

    def get_meetings(self) -> List[Dict]:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id,session_id,name,email,phone,selected_date,selected_time,product_context,created_at FROM meetings ORDER BY id DESC")
        rows = cursor.fetchall()
        conn.close()
        return [{"id": r[0], "session_id": r[1], "name": r[2], "email": r[3],
                 "phone": r[4], "date": r[5], "time": r[6], "product_context": r[7], "created_at": r[8]} for r in rows]

db_manager = DatabaseManager()
