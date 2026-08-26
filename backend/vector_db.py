import os
import sys
import httpx
from pathlib import Path
from typing import List, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models

DB_PATH = Path(__file__).parent / "data" / "qdrant"
COLLECTION_NAME = "brand_policies"

# Standard Gemini embedding model dimension is 768
VECTOR_DIMENSION = 768

# Vocabulary for local fallback vectorizer (TF-based semantic representation)
VOCABULARY = [
    "return", "refund", "shipping", "cancellation", "broken", "damaged", 
    "torn", "stale", "beans", "grinder", "flask", "equipment", "mist",
    "delivery", "unopened", "cancel", "replace", "shattered", "dent",
    "photo", "proof", "days", "hours", "perishable", " Mysore", "cap"
]

client: Optional[QdrantClient] = None

def get_client() -> QdrantClient:
    global client
    if client is None:
        DB_PATH.mkdir(parents=True, exist_ok=True)
        # Initialize Qdrant in persistent local directory mode
        client = QdrantClient(path=str(DB_PATH))
    return client

# ── Embedding Generator ───────────────────────────────────────────────────────

async def get_embedding(text: str, api_key: Optional[str] = None) -> List[float]:
    """
    Generate a 768-dimensional embedding vector for a given text.
    Uses Gemini API if key is available; falls back to deterministic local vectorizer.
    """
    key = api_key or os.getenv("GEMINI_API_KEY", "")
    if key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={key}"
            payload = {
                "model": "models/text-embedding-004",
                "content": {"parts": [{"text": text}]}
            }
            async with httpx.AsyncClient(timeout=10) as http_client:
                # Add x-goog-api-key header for compatibility with AQ. keys
                resp = await http_client.post(
                    url, 
                    json=payload, 
                    headers={"Content-Type": "application/json", "x-goog-api-key": key}
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["embedding"]["values"]
        except Exception as e:
            print(f"[Qdrant Vector DB] Gemini embedding failed ({e}). Falling back to local vectorizer.")
            
    # Deterministic Local Vectorizer (Term-Frequency Bag-of-Words mapped to 768 dimensions)
    # This allows Qdrant to run vector matches locally without any external APIs.
    text_lower = text.lower()
    vector = [0.0] * VECTOR_DIMENSION
    
    # Calculate simple frequency matches
    for i, vocab_word in enumerate(VOCABULARY):
        if vocab_word in text_lower:
            vector[i] = 1.0 + text_lower.count(vocab_word) * 0.5
            
    # Normalize the vector to unit length
    magnitude = sum(val ** 2 for val in vector) ** 0.5
    if magnitude > 0:
        vector = [val / magnitude for val in vector]
        
    return vector

# ── Database Initialization & Ingestion ────────────────────────────────────────

async def init_db() -> None:
    """
    Create the Qdrant collection and ingest default brand policies if not already present.
    """
    q_client = get_client()
    
    # Check if collection exists
    collections = q_client.get_collections().collections
    exists = any(c.name == COLLECTION_NAME for c in collections)
    
    if not exists:
        print(f"[Qdrant] Creating local collection '{COLLECTION_NAME}' (dim={VECTOR_DIMENSION})...")
        q_client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_DIMENSION,
                distance=models.Distance.COSINE
            )
        )
        
        # Import default BRANDS data to populate
        from backend.core import BRANDS
        
        points = []
        point_id = 1
        
        print("[Qdrant] Ingesting policy documents...")
        for brand in BRANDS:
            brand_id = brand["id"]
            for policy in brand["policies"]:
                content = policy["content"]
                title = policy["title"]
                policy_type = policy["type"]
                policy_id = policy["id"]
                
                # Combine title and content for embedding context
                text_to_embed = f"{title}: {content}"
                vector = await get_embedding(text_to_embed)
                
                points.append(
                    models.PointStruct(
                        id=point_id,
                        vector=vector,
                        payload={
                            "brand_id": brand_id,
                            "policy_id": policy_id,
                            "type": policy_type,
                            "title": title,
                            "content": content
                        }
                    )
                )
                point_id += 1
                
        q_client.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )
        print(f"[Qdrant] Successfully indexed {len(points)} policy vectors.")
    else:
        print(f"[Qdrant] Local collection '{COLLECTION_NAME}' already loaded.")

# ── RAG Search Query ──────────────────────────────────────────────────────────

async def search_policies(brand_id: str, query: str, limit: int = 3, api_key: Optional[str] = None) -> List[dict]:
    """
    Perform a vector similarity search in Qdrant.
    Enforces Brand Isolation via a strict brand_id metadata payload filter.
    """
    q_client = get_client()
    query_vector = await get_embedding(query, api_key=api_key)
    
    # Apply strict Brand Metadata Filtering
    # This prevents Brand A from ever searching/retrieving Brand B's data
    brand_filter = models.Filter(
        must=[
            models.FieldCondition(
                key="brand_id",
                match=models.MatchValue(value=brand_id)
            )
        ]
    )
    
    results = q_client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=brand_filter,
        limit=limit
    )
    
    # Map back to simple policy structure
    matched_policies = []
    for hit in results.points:
        p = hit.payload
        matched_policies.append({
            "id": p["policy_id"],
            "type": p["type"],
            "title": p["title"],
            "content": p["content"]
        })
        
    return matched_policies
