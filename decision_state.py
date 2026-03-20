from pydantic import BaseModel
from typing import List, Optional, Dict

class DecisionState(BaseModel):
    category: str = "unknown"
    budget: Optional[float] = None
    brandPreference: List[str] = []
    features: List[str] = []
    missingFields: List[str] = []
    
    # Agentic Intent Fields
    intent_state: str = "EXPLORING"  # EXPLORING, COMPARING, DECISION_READY
    intent_score: float = 0.0        # 0.0 to 100.0
    signals: List[str] = []          # e.g., "mentioned budget", "comparing models"
    
    history: List[Dict[str, str]] = []
    recommendations: List[Dict] = []
