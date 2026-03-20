import chromadb
import os
import json
from typing import List, Dict
from ai.ollama import embed_text
from services.product_service import load_products

class RAGService:
    def __init__(self):
        self.client = chromadb.PersistentClient(path="d:/SPD/data/chroma_db")
        self.collection = self.client.get_or_create_collection(
            name="products",
            metadata={"hnsw:space": "cosine"}
        )
        
    def index_products(self, products: List[Dict] = None):
        if products is None:
            products = load_products()
        
        # Batch processing for large datasets
        batch_size = 100
        for i in range(0, len(products), batch_size):
            batch = products[i:i + batch_size]
            ids = []
            documents = []
            metadatas = []
            embeddings = []
            
            for p in batch:
                text = f"""
Product: {p.get('name', 'N/A')}
Category: {p.get('category', 'N/A')}
Price: {p.get('price', 'N/A')} INR
Features: {', '.join(p.get('tags', []))}
""".strip()
                embedding = embed_text(text)
                
                if embedding:
                    ids.append(str(p.get('id', i + batch.index(p))))
                    documents.append(text)
                    metadatas.append(p)
                    embeddings.append(embedding)
            
            if ids:
                self.collection.upsert(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas,
                    embeddings=embeddings
                )
                print(f"Indexed batch {i//batch_size + 1}: {len(ids)} products.")

    def retrieve_relevant_products(self, query: str, category: str = None, n_results: int = 3) -> List[Dict]:
        query_embedding = embed_text(query)
        if not query_embedding:
            return []
            
        where_filter = {"category": category} if category and category != "unknown" else None
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter
        )
        
        # Typo Resilience: If strict category filter yields nothing, 
        # fall back to pure unbounded vector search.
        if not results['metadatas'] and where_filter:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
        
        return results['metadatas'][0] if results['metadatas'] else []

# Global instance
rag_service = RAGService()
