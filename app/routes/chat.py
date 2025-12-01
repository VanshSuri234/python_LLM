from fastapi import APIRouter
from ..models.schemas import ChatRequest, ChatAnswer, RetrievedChunk
from ..services.retrieval import retrieve
from ..services.llm import call_groq, build_prompt
from ..config import get_settings
import logging

router = APIRouter()
settings = get_settings()
logger = logging.getLogger(__name__)

@router.post("/query", response_model=ChatAnswer)
async def query_chat(payload: ChatRequest):
    # 1. Retrieve
    results = await retrieve(payload.question, top_k=payload.top_k)
    
    # 2. Gatekeeper (Strict Refusal)
    best_score = results[0]['rerank_score'] if results else -100
    
    if not results or best_score < settings.similarity_threshold:
        logger.info(f"⛔ Refused. Score: {best_score}")
        return ChatAnswer(
            answer="I cannot find information in the documents to answer this.",
            sources=[], refused=True, reasoning=f"Score {best_score:.2f} too low."
        )

    # 3. Generate
    sys_prompt = build_prompt(results)
    msgs = [{"role": "system", "content": sys_prompt}] + \
           [{"role": m.role, "content": m.content} for m in payload.history[-2:]] + \
           [{"role": "user", "content": payload.question}]
           
    ans = await call_groq(msgs)
    
    # 4. Response
    sources = [RetrievedChunk(
        score=r['rerank_score'], filename=r['metadata']['filename'], 
        page_no=int(r['metadata']['page_no']), chunk_id=int(r['metadata']['chunk_id']), 
        text_snippet=r['text'][:100]
    ) for r in results]
    
    return ChatAnswer(answer=ans, sources=sources)
