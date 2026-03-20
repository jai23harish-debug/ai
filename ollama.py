import requests
import os
import json
from typing import Dict, List

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma3:1b"
OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"
EMBED_MODEL = "nomic-embed-text"

def embed_text(text: str) -> List[float]:
    try:
        response = requests.post(OLLAMA_EMBED_URL, json={
            "model": EMBED_MODEL,
            "prompt": text
        })
        if response.status_code == 200:
            return response.json().get("embedding", [])
    except Exception as e:
        print(f"Ollama Embedding error: {e}")
    return []

def generate_rag_response_stream(query: str, context: str):
    prompt = f"""You are ETU, a friendly shopping assistant. Help the user find the right product.

Rules:
- Reply in 2-3 short sentences. Be natural and conversational.
- Do NOT write reasoning traces, bullet lists, or source links.
- If live product results are shown in context, briefly say what was found and tell user to check the product cards below.
- If the user's request is unclear, ask ONE simple clarifying question (e.g. budget or size).
- Never invent product names, prices, or URLs.

Context:
{context}

User: {query}
ETU:"""
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": MODEL,
            "prompt": prompt,
            "stream": True
        }, stream=True)
        
        if response.status_code == 200:
            for line in response.iter_lines():
                if line:
                    chunk = json.loads(line.decode("utf-8"))
                    token = chunk.get("response", "")
                    yield token
                    if chunk.get("done"):
                        break
        else:
            yield f"Error: Status {response.status_code}"
    except Exception as e:
        yield f"Connection Error: {e}"

def generate_rag_response(query: str, context: str) -> str:
    full_response = ""
    for chunk in generate_rag_response_stream(query, context):
        full_response += chunk
    return full_response

def generate_explanation(product: dict, user_priority: str) -> dict:
    prompt = f"""
    The user prioritized: {user_priority}.
    Product details: {product}
    Explain why this product is a good fit and its tradeoffs.
    Return ONLY JSON with keys "why" and "tradeoffs".
    """
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        })
        if response.status_code == 200:
            return json.loads(response.json().get("response", "{}"))
    except Exception as e:
        print(f"Explanation error: {e}")
    return {"why": "Excellent choice.", "tradeoffs": "Standard specs"}

def generate_comparison(products: List[Dict]) -> str:
    prompt = f"""
    Please provide a detailed comparison between these products:
    {products}
    
    Structure your answer with:
    - Key Differences
    - Pros & Cons of each
    - Final Verdict on which is best for whom
    """
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False
        })
        if response.status_code == 200:
            return response.json().get("response", "Comparison unavailable")
    except Exception as e:
        print(f"Comparison error: {e}")
    return "I couldn't generate a comparison at this time."
def summarize_search_results(query: str, snippets: str) -> str:
    prompt = f"""
    Summarize these web snippets for the query: '{query}'.
    Extract price, availability, and key specs.
    Snippets: {snippets}
    Answer in 2-3 concise sentences.
    """
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False
        })
        if response.status_code == 200:
            return response.json().get("response", "No summary available")
    except Exception as e:
        print(f"Summarization error: {e}")
    return snippets[:500] + "..." # Fallback to raw snippets
