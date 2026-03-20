import json
import os
from typing import List, Dict, Optional

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

def load_products() -> List[Dict]:
    all_products = []
    product_files = [f for f in os.listdir(DATA_DIR) if f.endswith(".json") and "products" in f]
    
    for filename in product_files:
        filepath = os.path.join(DATA_DIR, filename)
        try:
            with open(filepath, "r") as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_products.extend(data)
                elif isinstance(data, dict):
                    # In case it's a single product object instead of a list
                    all_products.append(data)
        except Exception as e:
            print(f"Error loading {filename}: {e}")
            
    return all_products

def filter_products(category: str, budget: Optional[str] = None) -> List[Dict]:
    products = load_products()
    filtered = [p for p in products if p["category"] == category]
    
    if budget:
        try:
            low, high = map(int, budget.split("-"))
            filtered = [p for p in filtered if low <= p["price"] <= high]
        except ValueError:
            pass
            
    return filtered

def get_product_by_id(product_id: str) -> Optional[Dict]:
    products = load_products()
    for p in products:
        if p["id"] == product_id:
            return p
    return None
