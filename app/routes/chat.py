from fastapi import APIRouter
from ..models.schemas import ChatRequest, ChatAnswer, RetrievedChunk
from ..services.retrieval import retrieve
from ..services.llm import call_groq, build_prompt, classify_intent
from ..config import get_settings
from ..core.resources import ResourceManager
import logging

# Safe import for modularity
try:
    from app.charts.retriever import retrieve_charts
except ImportError:
    # Fallback if chart module is missing/disabled
    async def retrieve_charts(q, k): return []

router = APIRouter()
settings = get_settings()
logger = logging.getLogger(__name__)

@router.post("/query", response_model=ChatAnswer)
async def query_chat(payload: ChatRequest):
    # 1. INTELLIGENCE: Classify & Rewrite
    # Result is now a dict: {"intent": "...", "query": "..."}
    router_response = await classify_intent(payload.question)
    
    intent = router_response["intent"]
    optimized_query = router_response["query"]
    
    logger.info(f"🧠 Intent: {intent} | 🔄 Rewrote: '{payload.question}' -> '{optimized_query}'")
    
    results = []
    
    # 2. RETRIEVAL STRATEGY
    # Case A: User wants a Chart
    if intent == "chart" and settings.enable_charts:
        # Search specifically in the 'pdf_rag_charts' collection
        results = await retrieve_charts(optimized_query, top_k=3)
        
        # FALLBACK: If no charts found, downgrade to Analysis (Text Search)
        # This prevents "I cannot find info" when the text actually has the answer.
        if not results:
            logger.info("⚠️ No charts found. Falling back to Text Search.")
            intent = "analysis"
            results = await retrieve(optimized_query, top_k=payload.top_k)
            
    # Case B: Standard Text Query (Factual or Analysis)
    else:
        results = await retrieve(optimized_query, top_k=payload.top_k)
    
    # 3. GATEKEEPER LOGIC
    best_score = results[0]['rerank_score'] if results else 0.0
    
    should_refuse = False
    refusal_reason = ""

    # Rule 1: Empty Search
    if not results:
        should_refuse = True
        refusal_reason = "No documents found in Vector DB."
    
    # Rule 2: Factual (Strict Mode)
    # We must enforce the threshold to prevent hallucination on numbers/dates.
    elif intent == "factual":
        if best_score < settings.threshold_factual:
            should_refuse = True
            refusal_reason = f"Score {best_score:.4f} < {settings.threshold_factual} (Strict)"
            
    # Rule 3: Analysis & Chart (Bypass Mode)
    # We IGNORE the score because Cross-Encoders hate summaries/charts.
    # If we have results (Rule 1 passed), we trust them and let the LLM decide.
    elif intent in ["analysis", "chart"]:
        should_refuse = False 

    if should_refuse:
        logger.info(f"⛔ Refused. {refusal_reason}")
        return ChatAnswer(
            answer="I cannot find relevant information in the documents to answer this.",
            sources=[], 
            refused=True, 
            reasoning=refusal_reason,
            intent=intent
        )

    # 4. GENERATION
    # We pass the optimized query implicitly via the context it found.
    # But we give the LLM the user's ORIGINAL question so the conversation feels natural.
    sys_prompt = build_prompt(results, intent=intent)
    
    msgs = [{"role": "system", "content": sys_prompt}] + \
           [{"role": m.role, "content": m.content} for m in payload.history[-2:]] + \
           [{"role": "user", "content": payload.question}]
           
    ans = await call_groq(msgs)
    
    # 5. RESPONSE
    sources = [RetrievedChunk(
        score=r.get('rerank_score', 0.0), 
        filename=r['metadata'].get('filename', 'unknown'), 
        page_no=int(r['metadata'].get('page_no', 0)), 
        chunk_id=0, # Charts might not have chunk IDs, default to 0
        text_snippet=r['text'][:100]
    ) for r in results]
    
    return ChatAnswer(
        answer=ans, 
        sources=sources, 
        reasoning=f"Mode: {intent} | Used: '{optimized_query}' | Score: {best_score:.4f}",
        intent=intent
    )