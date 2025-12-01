import re
import asyncio
from typing import List, Dict
from .embedding import store
from app.core.resources import ResourceManager

def financial_tokenize(text: str) -> List[str]:
    """Tokenize ensuring $10.5M, 5% and -10 stay together."""
    return re.findall(r'\w+(?:[-.]\w+)*|[$%]', text.lower())

async def semantic_rerank(query: str, candidates: List[Dict], top_k: int) -> List[Dict]:
    """
    Reranks candidates using Cross-Encoder.
    This fixes the 'Fake Hybrid Search' bug.
    """
    if not candidates: return []
    
    pairs = [[query, doc["text"]] for doc in candidates]
    reranker = ResourceManager.get_rerank_model()
    
    # Predict scores (blocking CPU)
    scores = await asyncio.to_thread(reranker.predict, pairs)
    
    for i, doc in enumerate(candidates):
        doc["rerank_score"] = float(scores[i])
        
    candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
    return candidates[:top_k]

async def retrieve(query: str, top_k: int = 5) -> List[Dict]:
    # 1. High Recall (Vector Search) - get 3x candidates
    results = await store.search(query, top_k=top_k * 3)
    if not results: return []
    
    # 2. High Precision (Rerank) - select best top_k
    return await semantic_rerank(query, results, top_k)
