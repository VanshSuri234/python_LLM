import logging
import httpx
from typing import List, Dict
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

# Global Async Client to prevent Port Exhaustion
_http_client = None

async def init_client():
    global _http_client
    _http_client = httpx.AsyncClient(timeout=60.0, limits=httpx.Limits(max_keepalive_connections=20))

async def close_client():
    if _http_client: await _http_client.aclose()

def build_prompt(context: List[Dict]) -> str:
    ctx_str = "\n".join([f"[Source: Page {c['metadata']['page_no']}] {c['text']}" for c in context])
    return (
        "You are a strict corporate assistant. Answer ONLY using the context below.\n"
        "Rules:\n1. Cite sources [Source: Page X].\n2. If not found, say 'Not found in document'.\n"
        f"Context:\n{ctx_str}"
    )

async def call_groq(messages: List[Dict]) -> str:
    if not settings.groq_api_key: return "API Key Missing."
    
    try:
        resp = await _http_client.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json={"model": "llama-3.3-70b-versatile", "messages": messages, "temperature": 0}
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"LLM Error: {e}")
        return "Error generating response."
