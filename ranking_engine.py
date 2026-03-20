from typing import List, Dict

def score_products(products: List[Dict], priority: str) -> List[Dict]:
    scored = []
    for p in products:
        score = 0
        
        # Priority mapping
        if priority == "camera":
            score += p.get("cameraScore", 0) * 1.5
            score += p.get("batteryScore", 0) * 0.5
        elif priority == "battery":
            score += p.get("batteryScore", 0) * 1.5
            score += p.get("cameraScore", 0) * 0.5
        else:
            score += p.get("cameraScore", 0)
            score += p.get("batteryScore", 0)
            
        # Value score (price factor - lower price is better for same specs, but here we simplify)
        # Normalized price score could be added, but let's keep it simple as requested.
        
        p_copy = p.copy()
        p_copy["score"] = round(score, 1)
        scored.append(p_copy)
        
    # Sort by score descending
    return sorted(scored, key=lambda x: x["score"], reverse=True)
