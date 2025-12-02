#!/usr/bin/env python3
"""
Generate synthetic vector data for vector search experiments.
Creates documents with embeddings for testing.
"""

import json
import random
import sys
from pathlib import Path

def generate_vector(dims=768):
    """Generate a random normalized vector."""
    vec = [random.gauss(0, 1) for _ in range(dims)]
    # Normalize
    norm = sum(x*x for x in vec) ** 0.5
    return [x/norm for x in vec] if norm > 0 else vec

def generate_document(doc_id, dims_768=768, dims_512=512, dims_1024=1024):
    """Generate a single document with vector embeddings."""
    categories = ["technology", "science", "business", "health", "education", "entertainment"]
    tags = ["ai", "machine-learning", "data", "research", "innovation", "development"]
    
    return {
        "id": f"doc_{doc_id}",
        "title": f"Document {doc_id}: A comprehensive guide to vector search",
        "content": f"This is the content of document {doc_id}. It contains information about vector search, embeddings, and similarity matching. Vector search enables semantic search capabilities in Elasticsearch.",
        "category": random.choice(categories),
        "tags": random.sample(tags, k=random.randint(1, 3)),
        "created_at": f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}T{random.randint(0,23):02d}:00:00Z",
        "updated_at": f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}T{random.randint(0,23):02d}:00:00Z",
        "embedding": generate_vector(dims_768),
        "embedding_512": generate_vector(dims_512),
        "embedding_1024": generate_vector(dims_1024),
        "metadata": {
            "author": f"author_{random.randint(1,10)}",
            "language": "en",
            "source": random.choice(["web", "api", "database"]),
            "quality_score": round(random.uniform(0.5, 1.0), 2)
        }
    }

def main():
    if len(sys.argv) < 3:
        print("Usage: generate-vector-data.py <output_file> <num_documents>")
        print("Example: generate-vector-data.py documents.json 10000")
        sys.exit(1)
    
    output_file = Path(sys.argv[1])
    num_docs = int(sys.argv[2])
    
    print(f"Generating {num_docs} documents...")
    
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        for i in range(num_docs):
            doc = generate_document(i)
            f.write(json.dumps(doc) + '\n')
            if (i + 1) % 1000 == 0:
                print(f"Generated {i + 1}/{num_docs} documents...")
    
    print(f"Done! Generated {num_docs} documents to {output_file}")
    print(f"File size: {output_file.stat().st_size / 1024 / 1024:.2f} MB")

if __name__ == '__main__':
    main()
