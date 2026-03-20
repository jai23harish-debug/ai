import sys
import os
import json
import csv
import argparse

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.rag_service import rag_service

def ingest_json(file_path):
    with open(file_path, "r") as f:
        data = json.load(f)
    rag_service.index_products(data)

def ingest_csv(file_path):
    data = []
    with open(file_path, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Convert numeric fields and tags
            if 'price' in row: row['price'] = int(row['price'])
            if 'tags' in row: row['tags'] = row['tags'].split(',')
            data.append(row)
    rag_service.index_products(data)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest large datasets into the RAG system.")
    parser.add_argument("file", help="Path to the JSON or CSV file.")
    args = parser.parse_args()
    
    if args.file.endswith(".json"):
        print(f"Ingesting JSON from {args.file}...")
        ingest_json(args.file)
    elif args.file.endswith(".csv"):
        print(f"Ingesting CSV from {args.file}...")
        ingest_csv(args.file)
    else:
        print("Unsupported file format. Please use .json or .csv")
    
    print("Ingestion complete.")
