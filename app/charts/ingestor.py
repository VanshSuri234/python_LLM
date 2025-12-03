import uuid
import logging
import base64
import io
import requests
from PIL import Image
from typing import List, Dict
from app.core.resources import ResourceManager
from app.config import get_settings

# NEW: Import DocItemLabel to identify Charts/Figures correctly
from docling.datamodel.document import DocItemLabel

logger = logging.getLogger(__name__)
settings = get_settings()

# Use the stable Vision model
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

def sanitize_image(pil_image) -> str:
    """
    Converts PIL Image to clean RGB JPEG base64 string.
    Fixes 'invalid image data' errors from Groq API and handles resizing.
    """
    try:
        buffer = io.BytesIO()
        # Convert to RGB to ensure compatibility (fixes CMYK/Grayscale issues)
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        
        # Resize if massive to save bandwidth/latency
        if pil_image.width > 1024 or pil_image.height > 1024:
            pil_image.thumbnail((1024, 1024))
            
        pil_image.save(buffer, format="JPEG", quality=85)
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    except Exception as e:
        logger.error(f"Image sanitization failed: {e}")
        return ""

def analyze_chart_with_groq(pil_image) -> str:
    """
    Sends PIL Image to Groq Vision.
    """
    if not settings.groq_api_key: return ""
    
    # STEP 1: Sanitize the image (Fixes 400 Error)
    b64_img = sanitize_image(pil_image)
    if not b64_img: return ""
    
    payload = {
        "model": VISION_MODEL,
        "messages": [{
            "role": "user", 
            "content": [
                {"type": "text", "text": "Analyze this image. If it is a financial chart (candlestick, line, bar) or a technical diagram, provide a detailed text summary of the trend, key values, and indicators. If it is just a decorative image or logo, say 'Not a chart'."},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
            ]
        }],
        "max_tokens": 500
    }
    
    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json=payload,
            timeout=45
        )
        if resp.status_code == 200:
            return resp.json()["choices"][0]["message"]["content"]
        else:
            logger.warning(f"Groq Vision API Error: {resp.status_code} - {resp.text}")
    except Exception as e:
        logger.error(f"Groq Vision Connection Error: {e}")
    return ""

def process_charts_from_docling(docling_doc, filename: str):
    """
    Iterates over Docling-detected figures/pictures.
    This is smarter than iterating all images, as it uses Layout Analysis.
    """
    if not settings.enable_charts: return

    logger.info(f"🎨 [Background] Processing Charts from Docling for {filename}...")
    
    client = ResourceManager.get_chroma_client()
    collection = client.get_or_create_collection("pdf_rag_charts")
    model = ResourceManager.get_embedding_model() 

    ids, docs, metas, embeddings = [], [], [], []
    count = 0
    
    # Iterate all items to find pictures/figures detected by Docling's AI
    for item, level in docling_doc.iterate_items():
        if hasattr(item, 'label') and item.label in [DocItemLabel.PICTURE, DocItemLabel.FIGURE]:
            try:
                # Docling extracts the crop for us!
                img_obj = item.get_image(docling_doc)
                if not img_obj: continue
                
                # Filter small icons (logos/bullets) - Heuristic
                if img_obj.width < 100 or img_obj.height < 100: continue

                desc = analyze_chart_with_groq(img_obj)
                
                # Filter out non-charts based on LLM response
                if not desc or "Not a chart" in desc or len(desc) < 20: continue
                
                # Accurately get the page number from the item's provenance
                page_no = item.prov[0].page_no if item.prov else 1
                
                chunk_text = f"CHART/FIGURE ANALYSIS (Page {page_no}): {desc}"
                
                ids.append(f"{filename}_chart_{uuid.uuid4().hex[:6]}")
                docs.append(chunk_text)
                metas.append({
                    "filename": filename,
                    "page_no": page_no,
                    "is_chart": True
                })
                embeddings.append(model.encode(chunk_text, normalize_embeddings=True).tolist())
                count += 1
                
            except Exception as e:
                logger.warning(f"Failed to process chart image item: {e}")

    if ids:
        collection.add(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings)
        logger.info(f"✅ [Background] Indexed {count} charts for {filename}")
    else:
        logger.info(f"🎨 No valid financial charts identified in {filename}.")