import os
import re
import shutil
import tempfile
import warnings
import asyncio  # Required for async execution
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, unquote, quote

# --- IMPORT BACKEND PIPELINE ---
from app.routes.documents import run_docling_pipeline
# Initialize DB resources so ingestion works from CLI
from app.core.resources import ResourceManager 

warnings.filterwarnings("ignore")

try:
    from xhtml2pdf import pisa
    PDF_GENERATION_AVAILABLE = True
except ImportError:
    PDF_GENERATION_AVAILABLE = False

# ==========================================
# CONFIGURATION
# ==========================================
API_KEY = "as$df34#afwe!WEs345dsf@sde5024wrWERsad"
BASE_DIR = "downloaded_pdfs"

URL_CATEGORIES = "https://shelf.definedgesecurities.com/wp-json/private/v1/books/categories"
URL_CHILDREN_TEMPLATE = "https://shelf.definedgesecurities.com/wp-json/private/v1/books/category/{slug}/children"
URL_POSTS_TEMPLATE = "https://shelf.definedgesecurities.com/wp-json/private/v1/books/category/{slug}/posts?page={page}&per_page=20"

HEADERS = {
    "x-ai-books-shelf-key": API_KEY,
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0",
}

def clean_filename(name: str) -> str:
    clean = re.sub(r'[\\/*?:"<>|]', "", name).strip()
    return clean[:100]

def is_pdf_url(url):
    if not url or not isinstance(url, str): return False
    return url.split('?')[0].lower().strip().endswith('.pdf')

# --- ASYNC WRAPPER FOR INGESTION ---
def trigger_ingestion(permanent_file_path: str, filename: str) -> None:
    """
    Creates a temp copy and runs the ASYNC ingestion pipeline synchronously.
    """
    print(f"    🚀 [Handoff] Starting ingestion for: {filename}")
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            shutil.copy2(permanent_file_path, tmp.name)
            tmp_path = tmp.name

        # CRITICAL FIX: Run the async pipeline using asyncio.run()
        asyncio.run(run_docling_pipeline(tmp_path, filename))
        
        print(f"    ✅ [Handoff] Successfully indexed {filename}")
    except Exception as e:
        print(f"    ❌ [Handoff] Failed to index {filename}: {e}")

def download_file(url: str, folder_path: str, custom_filename: str = None) -> None:
    try:
        if not custom_filename:
            parsed_url = urlparse(url)
            filename = os.path.basename(unquote(parsed_url.path))
            if not filename.lower().endswith(".pdf"): filename += ".pdf"
        else:
            filename = custom_filename

        filename = clean_filename(filename)
        filepath = os.path.join(folder_path, filename)

        if os.path.exists(filepath):
            print(f"      [Skipping] File exists: {filename}")
            return

        resp = requests.get(url, stream=True, headers=HEADERS, timeout=120)
        if resp.status_code == 200:
            with open(filepath, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"      [Saved] Original copy kept in {folder_path}")
            
            # Trigger ingestion
            trigger_ingestion(filepath, filename)
        else:
            print(f"      [Error] HTTP {resp.status_code}")
    except Exception as e:
        print(f"      [Exception] {e}")

def create_pdf_from_html(html_content: str, title: str, folder_path: str) -> None:
    if not PDF_GENERATION_AVAILABLE: return
    
    filename = f"{clean_filename(title)}.pdf"
    filepath = os.path.join(folder_path, filename)

    if os.path.exists(filepath): return

    try:
        with open(filepath, "wb") as pdf_file:
            pisa.CreatePDF(f"<html><body><h1>{title}</h1>{html_content}</body></html>", dest=pdf_file)
        trigger_ingestion(filepath, filename)
    except Exception as e:
        print(f"      [Exception] PDF Gen Error: {e}")

def fetch_posts_and_download(slug, folder_path, context_name):
    current_page = 1
    total_pages = 1
    safe_slug = quote(slug)
    
    while current_page <= total_pages:
        print(f"    -> Fetching posts for '{context_name}' (Page {current_page})...")
        url = URL_POSTS_TEMPLATE.format(slug=safe_slug, page=current_page)
        
        try:
            resp = requests.get(url, headers=HEADERS)
            if resp.status_code != 200: break
            
            data = resp.json()
            if current_page == 1: total_pages = data.get("total_pages", 1)
            
            posts = data.get("posts", [])
            for post in posts:
                title = post.get("title", "Untitled")
                content = post.get("content", "")
                acf = post.get("acf", False)
                pdf_found = False

                # 1. Check Links
                soup = BeautifulSoup(content, "html.parser")
                for link in soup.find_all("a", href=True):
                    if is_pdf_url(link['href']):
                        download_file(link['href'], folder_path)
                        pdf_found = True

                # 2. Check Embeds
                if not pdf_found:
                    for tag in soup.find_all(['iframe', 'embed']):
                        src = tag.get('src')
                        if is_pdf_url(src):
                            download_file(src, folder_path, custom_filename=f"{title}.pdf")
                            pdf_found = True

                # 3. Check ACF
                if not pdf_found and isinstance(acf, dict):
                    for val in acf.values():
                        if isinstance(val, str) and is_pdf_url(val):
                            download_file(val, folder_path)
                            pdf_found = True

                # 4. Generate PDF from HTML
                if not pdf_found and content:
                    create_pdf_from_html(content, title, folder_path)
            
            current_page += 1
        except Exception as e:
            print(f"    [Error] {e}")
            break

def main():
    # Warm up DB connection
    ResourceManager.initialize_all()
    
    os.makedirs(BASE_DIR, exist_ok=True)
    print("--- Starting Sync ---")
    
    try:
        resp = requests.get(URL_CATEGORIES, headers=HEADERS)
        books = resp.json() if resp.status_code == 200 else []
    except:
        return

    for book in books:
        book_name = clean_filename(book.get("name", "Unknown"))
        book_slug = book.get("slug")
        book_folder = os.path.join(BASE_DIR, book_name)
        os.makedirs(book_folder, exist_ok=True)
        
        print(f"=== Book: {book_name} ===")
        
        # Check Children
        try:
            child_resp = requests.get(URL_CHILDREN_TEMPLATE.format(slug=quote(book_slug)), headers=HEADERS)
            units = child_resp.json() if child_resp.status_code == 200 else []
        except:
            units = []

        if units:
            for unit in units:
                unit_name = clean_filename(unit.get("name", "Unknown"))
                unit_folder = os.path.join(book_folder, unit_name)
                os.makedirs(unit_folder, exist_ok=True)
                fetch_posts_and_download(unit.get("slug"), unit_folder, unit_name)
        else:
            fetch_posts_and_download(book_slug, book_folder, book_name)

if __name__ == "__main__":
    main()