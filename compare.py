from fastapi import APIRouter
from typing import List
from services.product_service import get_product_by_id
from ai.ollama import generate_comparison

router = APIRouter()

@router.post("/compare")
async def post_compare(compare_data: dict):
    product_ids = compare_data.get("products", [])
    
    products = []
    for pid in product_ids:
        p = get_product_by_id(pid)
        if p:
            products.append(p)
            
    if not products:
        return {"comparison": "No products found for comparison."}
        
    comparison = generate_comparison(products)
    
    return {"comparison": comparison}
