import requests
import json

BASE_URL = "http://localhost:8000"

def test_query():
    print("\n--- Testing /query ---")
    payload = {
        "query": "Recommend a smartphone under 30000 INR with a good camera.",
        "session_id": "test_session"
    }
    response = requests.post(f"{BASE_URL}/query", json=payload)
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))

def test_refine():
    print("\n--- Testing /refine ---")
    payload = {
        "category": "smartphone",
        "budget": "20000-40000",
        "priority": "battery"
    }
    response = requests.post(f"{BASE_URL}/refine", json=payload)
    print(f"Status: {response.status_code}")
    print(f"Number of products: {len(response.json().get('products', []))}")

def test_compare():
    print("\n--- Testing /compare ---")
    # This assumes we have some IDs. In a real test, we'd get these from /refine
    payload = {
        "products": ["ext1", "ext2"]
    }
    response = requests.post(f"{BASE_URL}/compare", json=payload)
    print(f"Status: {response.status_code}")
    print(response.json().get("comparison"))

if __name__ == "__main__":
    try:
        test_refine()
        test_query()
        test_compare()
    except Exception as e:
        print(f"Test failed: {e}")
