import sys
import os

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.rag_service import rag_service

if __name__ == "__main__":
    print("Indexing products...")
    rag_service.index_products()
    print("Indexing complete.")
