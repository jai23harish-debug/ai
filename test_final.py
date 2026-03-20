import requests
import json

BASE_URL = "http://localhost:8000"

def test_system_integrations():
    print("--- Final System Verification ---")
    
    # 1. Test Typo Resilience and Intent Score
    payload1 = {
        "query": "What is the budegt for the newest S24 phone?",
        "session_id": "test_session_final"
    }
    r1 = requests.post(f"{BASE_URL}/query", json=payload1)
    d1 = r1.json()
    print(f"Query 1 (budegt): Score={d1['intent_score']}%, Signals={d1['signals']}")
    
    # 2. Test Transaction and Action Trigger
    payload2 = {
        "query": "Where can I buyy this? I am ready for purchase.",
        "session_id": "test_session_final"
    }
    r2 = requests.post(f"{BASE_URL}/query", json=payload2)
    d2 = r2.json()
    print(f"Query 2 (ready to purchase): Score={d2['intent_score']}%, Can Trigger={d2['can_trigger_action']}")

if __name__ == "__main__":
    try:
        test_system_integrations()
    except Exception as e:
        print(f"Final testing failed: {e}")
