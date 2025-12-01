import pdfplumber
import pytesseract
from pdf2image import convert_from_path
import logging
import re
from typing import List, Dict

logger = logging.getLogger(__name__)

def is_page_empty(text: str) -> bool:
    # If text is suspiciously short, treat as scanned/empty
    return not text or len(text.strip()) < 50

def ocr_page(pdf_path: str, page_number: int) -> str:
    """Fallback OCR for scanned pages."""
    try:
        images = convert_from_path(pdf_path, first_page=page_number, last_page=page_number)
        if images:
            return pytesseract.image_to_string(images[0])
    except Exception as e:
        logger.error(f"OCR failed for p{page_number}: {e}")
    return ""

def clean_header_footer(text: str) -> str:
    """Strip common headers/footers to reduce noise."""
    lines = text.split('\n')
    if len(lines) < 3: return text
    
    # Check top/bottom lines for "Page X of Y" patterns
    if re.match(r'^(page\s+)?\d+(\s+of\s+\d+)?$', lines[0].lower().strip()):
        lines = lines[1:]
    if re.match(r'^(page\s+)?\d+(\s+of\s+\d+)?$', lines[-1].lower().strip()) or "confidential" in lines[-1].lower():
        lines = lines[:-1]
    return '\n'.join(lines)

def extract_pdf_content(file_path: str) -> List[Dict]:
    pages_content = []
    try:
        with pdfplumber.open(file_path) as pdf:
            logger.info(f"📄 Processing {len(pdf.pages)} pages...")
            for i, page in enumerate(pdf.pages):
                page_num = i + 1
                # extract_text(layout=True) would be better for pure tables, 
                # but standard extraction is safer for general RAG text flow.
                text = page.extract_text(x_tolerance=2, y_tolerance=2) or ""
                
                if is_page_empty(text):
                    logger.warning(f"⚠️ Page {page_num} empty. Running OCR.")
                    text = ocr_page(file_path, page_num)
                
                text = clean_header_footer(text)
                pages_content.append({"page_no": page_num, "text": text})
                
    except Exception as e:
        if "password" in str(e).lower():
            raise ValueError("PDF is password protected.")
        raise e
    return pages_content

