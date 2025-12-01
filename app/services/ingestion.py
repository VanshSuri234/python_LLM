import logging
import re
import unicodedata
from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

def normalize_text(text: str) -> str:
    """
    Standardize text. 
    Crucial: Preserves newlines (\n) to keep Tables intact.
    """
    text = unicodedata.normalize('NFKC', text)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    text = re.sub(r'[ \t]+', ' ', text) # Collapse spaces/tabs only
    text = re.sub(r'\n{3,}', '\n\n', text) # Max 2 newlines
    return text.strip()

def chunk_content(pages: List[Dict], filename: str) -> List[Dict]:
    """
    Per-Page Chunking ensures citations (Page X) are 100% accurate.
    """
    final_chunks = []
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    chunk_counter = 0
    for page in pages:
        clean = normalize_text(page['text'])
        if not clean: continue
            
        chunks = splitter.split_text(clean)
        for txt in chunks:
            final_chunks.append({
                "filename": filename,
                "page_no": page["page_no"], # Correct Page Number
                "chunk_id": chunk_counter,
                "text": txt,
                "metadata": {"source": filename, "page": str(page["page_no"])}
            })
            chunk_counter += 1
            
    return final_chunks
