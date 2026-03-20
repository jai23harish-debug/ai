import re
from typing import Tuple, List

def is_fuzzy_match(word: str, query: str) -> bool:
    """
    Checks if a word or a version of it with 1-character difference 
    is present in the query as a standalone word (roughly).
    """
    query_words = re.findall(r'\w+', query.lower())
    for q_word in query_words:
        if word == q_word:
            return True
        if len(word) < 3: continue
        
        # Check distance 1 (substitution, insertion, deletion)
        if abs(len(word) - len(q_word)) > 1:
            continue
            
        # Very simple distance 1 check
        if len(word) == len(q_word):
            # Substitution
            diffs = sum(1 for a, b in zip(word, q_word) if a != b)
            if diffs <= 1: return True
        elif len(word) < len(q_word):
            # Insertion in q_word
            for i in range(len(q_word)):
                if q_word[:i] + q_word[i+1:] == word:
                    return True
        else:
            # Deletion in q_word (insertion in word)
            for i in range(len(word)):
                if word[:i] + word[i+1:] == q_word:
                    return True
    return False

def parse_intent_advanced(query: str, current_score: float) -> Tuple[str, float, List[str]]:
    """
    Analyzes query for state transition and confidence scoring.
    Returns: (state, new_score, signals)
    """
    query = query.lower()
    signals = []
    new_score = current_score
    
    # 1. Scoring Logic (Incremental) with Typo Resilience
    budget_keywords = ["rs", "budget", "inr", "price", "cost", "value"]
    if any(is_fuzzy_match(w, query) for w in budget_keywords):
        new_score += 20
        signals.append("Budget Signal")
    
    compare_keywords = ["vs", "compare", "better", "difference", "comparison"]
    if any(is_fuzzy_match(w, query) for w in compare_keywords):
        new_score += 15
        signals.append("Comparison Signal")
        
    transaction_keywords = ["buy", "purchase", "order", "get", "store", "deal"]
    if any(is_fuzzy_match(w, query) for w in transaction_keywords):
        new_score += 30
        signals.append("Transaction Signal")
        
    if len(query.split()) > 10:
        new_score += 10
        signals.append("Detail Signal")

    # Cap score at 100
    new_score = min(100.0, new_score)
    
    # 2. State Classification
    if new_score >= 80:
        state = "DECISION_READY"
    elif new_score >= 40 or "Comparison Signal" in signals:
        state = "COMPARING"
    else:
        state = "EXPLORING"
        
    return state, new_score, signals
