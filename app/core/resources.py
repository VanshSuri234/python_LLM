import logging
from functools import lru_cache
from sentence_transformers import SentenceTransformer, CrossEncoder
import chromadb
from chromadb.config import Settings as ChromaSettings
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

class ResourceManager:
    """
    Singleton Manager: Ensures we only load heavy models ONCE.
    """
    _embed_model = None
    _rerank_model = None
    _chroma_client = None

    @classmethod
    def get_embedding_model(cls):
        if cls._embed_model is None:
            logger.info(f"🧠 Loading Embedding Model: {settings.embed_model}")
            cls._embed_model = SentenceTransformer(settings.embed_model)
        return cls._embed_model

    @classmethod
    def get_rerank_model(cls):
        if cls._rerank_model is None:
            logger.info(f"⚖️ Loading Rerank Model: {settings.rerank_model}")
            cls._rerank_model = CrossEncoder(settings.rerank_model)
        return cls._rerank_model

    @classmethod
    def get_chroma_client(cls):
        if cls._chroma_client is None:
            logger.info(f"💾 Connecting to ChromaDB at {settings.chroma_db_path}")
            cls._chroma_client = chromadb.PersistentClient(
                path=settings.chroma_db_path,
                settings=ChromaSettings(anonymized_telemetry=False)
            )
        return cls._chroma_client
