import json
import os
from typing import List, Dict

def prepare_data():
    """
    Converts product catalog and potential interactions into Alpaca-style fine-tuning data.
    """
    input_files = [
        "d:/SPD/data/products.json",
        "d:/SPD/data/scraped_products.json",
        "d:/SPD/data/massive_products_1.json",
        "d:/SPD/data/massive_products_2.json",
        "d:/SPD/data/external_products.json"
    ]
    
    output_file = "d:/SPD/data/finetune_data.jsonl"
    training_data = []

    for file_path in input_files:
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                products = json.load(f)
                for p in products:
                    # Create a "Requirement Gathering" example
                    training_data.append({
                        "instruction": f"Recommend a {p['category']} from {p.get('brand', 'any brand')} with a budget around {p['price']} INR.",
                        "input": "",
                        "output": f"I recommend the {p['name']}. It features a {p.get('processor', 'powerful processor')} and is priced at **{p['price']} INR**. Link: {p.get('url', 'N/A')}"
                    })
                    
                    # Create a "Comparison" example if we have enough info
                    # (Simplified for this script)
    
    with open(output_file, "w") as f:
        for entry in training_data:
            f.write(json.dumps(entry) + "\n")
            
    print(f"Dataset generated with {len(training_data)} examples at {output_file}")

if __name__ == "__main__":
    prepare_data()
