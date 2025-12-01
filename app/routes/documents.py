from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from app.services.pdf_processor import extract_pdf_content
from app.services.ingestion import chunk_content
from app.services.embedding import store
import shutil
import os
import uuid
import logging
import asyncio

router = APIRouter()
logger = logging.getLogger(__name__)
TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)

def background_process(file_path: str, filename: str):
    """Background task to avoid blocking the API."""
    try:
        pages = extract_pdf_content(file_path)
        chunks = chunk_content(pages, filename)
        asyncio.run(store.add_chunks(chunks))
        logger.info(f"✅ Indexed {filename}")
    except Exception as e:
        logger.error(f"❌ Failed {filename}: {e}")
    finally:
        if os.path.exists(file_path): os.remove(file_path)
        
# In app/routes/documents.py

from typing import List, Dict
import asyncio

# ... existing imports ...

# In app/routes/documents.py

import asyncio 
# ... other imports ...

# ... existing routes: upload_document, list_documents ...

@router.delete("/clear")
async def clear_documents():
    """
    Deletes the entire ChromaDB collection, removing all documents, chunks, and embeddings.
    """
    # Run the synchronous store.clear() method in a separate thread 
    # to avoid blocking the FastAPI event loop.
    await store.clear()
    return {"status": "ok", "message": "All documents have been cleared from the database."}

@router.get("/list")
async def list_documents():
    """
    Returns a list of all uploaded files and their stats.
    """
    # Run in threadpool to prevent blocking the event loop
    return await asyncio.to_thread(store.get_all_documents)

@router.post("/upload")
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(400, "Only PDF allowed.")
    
    safe_name = f"{uuid.uuid4()}_{file.filename}"
    path = os.path.join(TEMP_DIR, safe_name)
    
    try:
        with open(path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        background_tasks.add_task(background_process, path, file.filename)
        return {"filename": file.filename, "status": "queued", "message": "Processing in background"}
    except Exception as e:
        raise HTTPException(500, str(e))
