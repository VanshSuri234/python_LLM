import uuid
import logging
import base64
import io
import time
import re
import hashlib
import requests
from typing import List, Any, Optional
from app.core.resources import ResourceManager
from app.config import get_settings
from docling.datamodel.document import DocItemLabel

logger = logging.getLogger(__name__)
settings = get_settings()

# --- CONFIGURATION ---
# Points to your custom vision_server.py running on Port 8001
VISION_API_URL = "http://localhost:8001/analyze"

def sanitize_image(pil_image) -> str:
    """Converts PIL Image to clean RGB JPEG base64 string."""
    try:
        buffer = io.BytesIO()
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        
        # Resize to 1024x1024 to save VRAM/tokens
        if pil_image.width > 1024 or pil_image.height > 1024:
            pil_image.thumbnail((1024, 1024))
            
        pil_image.save(buffer, format="JPEG", quality=85)
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    except Exception as e:
        logger.error(f"Image sanitization failed: {e}")
        return ""

def call_vision_server(b64_img: str, known_id: str = None) -> str:
    """
    Sends image to the local Vision Server (Port 8001).
    """
    # 1. Construct Prompt - UPDATED: Removed "Do not repeat ID" to help RAG accuracy
    if known_id:
        prompt = (
            f"You are a financial chart analyst. This image is identified as '{known_id}' from the document.\n"
            f"TASK: Provide a dense, detailed summary of the chart content, data trends, X/Y axes, and key labels.\n"
            f"IMPORTANT: Start your response by stating 'This is a description of {known_id}' to ensure correct indexing."
        )
    else:
        prompt = (
            "You are a financial chart analyst. Extract metadata and describe this chart.\n"
            "1. EXTRACT LABEL: Look for 'Figure X.X', 'Fig X', or 'Chart X' labels inside the image.\n"
            "   - If found, start your response with 'ID: Figure X.X'.\n"
            "2. DESCRIBE: Provide a dense summary of the data, trends, and axes."
        )

    # 2. Build Payload
    payload = {
        "image_base64": b64_img,
        "prompt": prompt
    }
    
    # 3. Send Request with Retry
    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = requests.post(
                VISION_API_URL,
                json=payload,
                timeout=120 
            )
            
            if resp.status_code == 200:
                result = resp.json()
                return result.get("description", "")
            else:
                logger.warning(f"Vision API Error {resp.status_code}: {resp.text}")
                return ""
                
        except requests.exceptions.ConnectionError:
            logger.error(f"❌ Connection Error (Attempt {attempt+1}): Is 'vision_server.py' running on Port 8001?")
            time.sleep(2)
        except Exception as e:
            logger.error(f"Vision API Error: {e}")
            time.sleep(2)
            
    return ""

def find_caption_in_neighbors(items: List[Any], current_idx: int) -> Optional[str]:
    """Scans neighbors for text patterns like 'Figure 5.5'."""
    # Robust pattern for various figure labeling styles
    caption_pattern = r'(?:Figure|Fig\.?|Chart|Plate|Graph)\s*(\d+(?:[\.-]\d+)*[a-zA-Z]?)'
    priority_offsets = [1, -1, 2, -2] 
    
    for offset in priority_offsets:
        idx = current_idx + offset
        if idx < 0 or idx >= len(items): continue
        neighbor = items[idx]
        
        if hasattr(neighbor, 'label') and neighbor.label in [DocItemLabel.PAGE_HEADER, DocItemLabel.PAGE_FOOTER]:
            continue
        
        if hasattr(neighbor, 'text') and neighbor.text:
            text = neighbor.text.strip()
            if len(text) > 250: continue 
            match = re.search(caption_pattern, text, re.IGNORECASE)
            if match:
                # Return the full match (e.g., "Figure 5.10") for better context
                return match.group(0)
    return None

def extract_figure_id_from_llm(text: str) -> Optional[str]:
    """Extracts Figure ID from the Vision Model's text response."""
    if not text: return None
    strict_pattern = r'(?:Figure|Fig\.?|Chart|Plate|Graph)\s*(\d+(?:[\.-]\d+)*[a-zA-Z]?)'
    match = re.search(strict_pattern, text, re.IGNORECASE)
    if match: return match.group(0)
    return None

def process_charts_from_docling(docling_doc, filename: str):
    """
    Ingests charts using Docling Layout + Custom Vision Server (Port 8001).
    """
    if not settings.enable_charts: 
        logger.info("🚫 Chart processing disabled in settings.")
        return

    logger.info(f"🎨 [Chart Ingestion] Scanning {filename} for images...")
    
    client = ResourceManager.get_chroma_client()
    collection = client.get_or_create_collection("pdf_rag_charts")
    model = ResourceManager.get_embedding_model() 

    ids, docs, metas, embeddings = [], [], [], []
    count = 0
    skipped_count = 0
    processed_hashes = set()
    
    all_items = [item for item, level in docling_doc.iterate_items()]
    
    for i, item in enumerate(all_items):
        if hasattr(item, 'label') and item.label == DocItemLabel.PICTURE:
            try:
                img_obj = item.get_image(docling_doc)
                if not img_obj or img_obj.width < 100: 
                    skipped_count += 1
                    continue

                # 1. Duplicate Check
                buf = io.BytesIO()
                img_obj.save(buf, format="JPEG")
                img_hash = hashlib.md5(buf.getvalue()).hexdigest()
                if img_hash in processed_hashes: 
                    skipped_count += 1
                    continue
                processed_hashes.add(img_hash)

                # 2. Layout Analysis (Caption)
                detected_id = find_caption_in_neighbors(all_items, i)

                # 3. Vision Analysis (Call Custom Server)
                logger.info(f"   -> Image on Page {item.prov[0].page_no} (Ref: {detected_id if detected_id else 'None'}). Sending to Vision Server...")
                desc = call_vision_server(sanitize_image(img_obj), known_id=detected_id)
                
                if not desc or len(desc) < 20:
                    skipped_count += 1
                    continue
                
                # 4. Final ID Resolution
                final_id = detected_id if detected_id else extract_figure_id_from_llm(desc)
                page_no = item.prov[0].page_no if item.prov else 1
                
                # Create the semantic chunk with explicit visual tagging
                chunk_text = f"--- [VISUAL DATA] ---\nCHART/FIGURE ANALYSIS (Page {page_no}, ID: {final_id}): {desc}"
                
                ids.append(f"{filename}_chart_{uuid.uuid4().hex[:6]}")
                docs.append(chunk_text)
                
                # 5. METADATA UPDATE: Fixes "Document: Unknown"
                metas.append({
                    "source": filename,       # CRITICAL: Your retriever looks for 'source'
                    "filename": filename,     # Kept for compatibility
                    "page_no": int(page_no),
                    "is_chart": True,
                    "figure_id": str(final_id) if final_id else "unknown",
                    "visual_summary": desc    # Stored for retrieval.py logic
                })
                
                # Generate embedding
                embeddings.append(model.encode(chunk_text, normalize_embeddings=True).tolist())
                count += 1
                
            except Exception as e:
                logger.error(f"   -> ERROR processing image: {e}")
                skipped_count += 1

    # 6. Batch add to ChromaDB
    if ids:
        collection.add(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings)
        logger.info(f"✅ [Background] Indexed {count} charts for {filename}")
    else:
        logger.info(f"ℹ️ [Info] No valid charts found in {filename}.")