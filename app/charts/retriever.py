import logging
from typing import List, Dict
from app.core.resources import ResourceManager

logger = logging.getLogger(__name__)

async def retrieve_charts(query: str, top_k: int = 3) -> List[Dict]:
    """
    Searches the 'pdf_rag_charts' collection for visual data.
    """
    client = ResourceManager.get_chroma_client()
    try:
        coll = client.get_collection("pdf_rag_charts")
    except Exception:
        logger.warning("Chart collection 'pdf_rag_charts' does not exist yet.")
        return [] 
    
    # Reuse the shared embedding model
    model = ResourceManager.get_embedding_model()
    q_emb = model.encode(query, normalize_embeddings=True).tolist()
    
    try:
        res = coll.query(
            query_embeddings=[q_emb], 
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
    except Exception as e:
        logger.error(f"Chart retrieval failed: {e}")
        return []
    
    out = []
    if not res["ids"] or not res["ids"][0]: 
        return out
    
    for i in range(len(res["ids"][0])):
        # Calculate a relevance score based on distance
        # Lower distance = higher similarity
        distance = res["distances"][0][i]
        score = 1.0 - distance if distance < 1.0 else 0.01
        
        doc_text = res["documents"][0][i]
        metadata = res["metadatas"][0][i]
        
        # Verify it's actually a chart chunk (Double Check)
        if "CHART" in doc_text or "FIGURE" in doc_text:
            out.append({
                "text": doc_text,
                "metadata": metadata,
                "rerank_score": round(score, 4)
            })
        
    return out