from fastapi import APIRouter
from typing import Optional
from models.decision_state import DecisionState
from services.product_service import filter_products
from services.ranking_engine import score_products
from ai.ollama import generate_explanation

router = APIRouter()

@router.post("/refine")
async def post_refine(refine_data: dict):
    category = refine_data.get("category")
    budget = refine_data.get("budget")
    priority = refine_data.get("priority")
    
    # Load and filter products
    filtered = filter_products(category, budget)
    
    # Score products
    ranked = score_products(filtered, priority)
    
    # Add AI explanation to each product (for brevity in this example, we'll do the top products or all)
    # Note: In a real production system, you might want to do this asynchronously or only for selected ones.
    for p in ranked[:3]: # AI explanation for top 3
        explanation = generate_explanation(p, priority)
        p["why"] = explanation["why"]
        p["tradeoffs"] = explanation["tradeoffs"]
        
    return {"products": ranked}
