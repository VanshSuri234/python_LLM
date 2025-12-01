import logging
import asyncio
from typing import List, Dict
from app.core.resources import ResourceManager
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

class EmbeddingStore:
    def __init__(self):
        self.client = ResourceManager.get_chroma_client()
        self.collection = self.client.get_or_create_collection(
            name="pdf_rag_prod",
            metadata={"hnsw:space": "cosine"}
        )
        
    async def clear(self):
        """Asynchronously clears the entire ChromaDB collection."""
        await asyncio.to_thread(self._clear_sync)

    def _clear_sync(self):
        """Synchronously clears and recreates the ChromaDB collection."""
        COLLECTION_NAME = "pdf_rag_prod" # Using the name defined in __init__
        try:
            # Delete the existing collection
            self.client.delete_collection(COLLECTION_NAME)
        except ValueError:
            pass # Ignore if the collection doesn't exist
            
        # Recreate the collection and update self.collection reference
        # NOTE: It is critical to update self.collection or subsequent calls will fail
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"ChromaDB collection '{COLLECTION_NAME}' cleared and recreated.")

    def _sanitize(self, meta: Dict) -> Dict:
        """Prevent DB crash on None types."""
        return {k: str(v) if isinstance(v, (list, dict, type(None))) else v for k, v in meta.items()}

    async def add_chunks(self, chunks: List[Dict]):
        if not chunks: return
        # Async offload to prevent blocking main thread
        await asyncio.to_thread(self._add_sync, chunks)

    def _add_sync(self, chunks: List[Dict]):
        model = ResourceManager.get_embedding_model()
        texts = [c["text"] for c in chunks]
        embeddings = model.encode(texts, normalize_embeddings=True)
        
        ids, docs, metas = [], [], []
        for i, c in enumerate(chunks):
            ids.append(f"{c['filename']}_{c['chunk_id']}")
            docs.append(c["text"])
            m = c.get("metadata", {})
            m.update({"filename": c["filename"], "page_no": c["page_no"], "chunk_id": c["chunk_id"]})
            metas.append(self._sanitize(m))

        self.collection.upsert(ids=ids, documents=docs, embeddings=embeddings.tolist(), metadatas=metas)

    async def search(self, query: str, top_k: int = 5) -> List[Dict]:
        return await asyncio.to_thread(self._search_sync, query, top_k)
    
    def get_all_documents(self) -> List[Dict]:
        """
        Retrieves a summary of all uploaded documents.
        """
        try:
            # Fetch ONLY metadata to save bandwidth (don't fetch heavy text/embeddings)
            results = self.collection.get(include=["metadatas"])
            metas = results.get("metadatas", []) or []
            
            # Aggregate by filename
            docs = {}
            for m in metas:
                if not m: continue
                fname = m.get("filename", "unknown")
                if fname not in docs:
                    docs[fname] = {"filename": fname, "pages": set(), "chunk_count": 0}
                
                docs[fname]["chunk_count"] += 1
                # Track unique pages
                if "page_no" in m:
                    docs[fname]["pages"].add(m["page_no"])
            
            # Format for API
            output = []
            for d in docs.values():
                output.append({
                    "filename": d["filename"],
                    "chunks": d["chunk_count"],
                    "pages": len(d["pages"])
                })
            return output
            
        except Exception as e:
            logger.error(f"Failed to list documents: {e}")
            return []

    def _search_sync(self, query: str, top_k: int):
        model = ResourceManager.get_embedding_model()
        q_emb = model.encode(query, normalize_embeddings=True).tolist()
        res = self.collection.query(query_embeddings=[q_emb], n_results=top_k, include=["documents", "metadatas", "distances"])
        
        out = []
        if not res["ids"] or not res["ids"][0]: return out
        
        for i in range(len(res["ids"][0])):
            out.append({
                "text": res["documents"][0][i],
                "metadata": res["metadatas"][0][i],
                "score": 1.0 - res["distances"][0][i]
            })
        return out

store = EmbeddingStore()
