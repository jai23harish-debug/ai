import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.intent_parser import parse_intent_advanced

def test_intent_typos():
    test_cases = [
        ("what is the budegt for this phone?", "Budget Signal"),
        ("I want to comparee these two laptops", "Comparison Signal"),
        ("Where can I buyy this?", "Transaction Signal"),
        ("Check the priece of macbook", "Budget Signal"),
    ]
    
    print("--- Testing Intent Typo Resilience ---")
    score = 0.0
    for query, expected_signal in test_cases:
        state, new_score, signals = parse_intent_advanced(query, score)
        found = expected_signal in signals
        status = "PASS" if found else "FAIL"
        print(f"Query: '{query}' -> Signal Found: {signals} -> {status}")
        score = new_score

if __name__ == "__main__":
    test_intent_typos()
