import re
from typing import List
from models.decision_state import DecisionState

def analyze_gaps(state: DecisionState) -> List[str]:
    """
    Identifies what information is missing to make a solid recommendation.
    """
    gaps = []
    
    if state.category == "unknown":
        gaps.append("Product Category (Mobile/Laptop)")
    
    if not state.budget:
        gaps.append("Budget Range")
        
    if not state.brandPreference:
        gaps.append("Brand Preference")
        
    if not state.features:
        gaps.append("Key Features (e.g., Camera, Gaming, Battery)")
        
    return gaps
