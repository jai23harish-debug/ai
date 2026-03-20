import sys
import os

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.rag_service import rag_service
from services.product_service import load_products

def main():
    print("Loading all products from data directory...")
    products = load_products()
    print(f"Found {len(products)} products.")
    
    print("Starting indexing into ChromaDB...")
    rag_service.index_products(products)
    print("Indexing complete!")

if __name__ == "__main__":
    main()
