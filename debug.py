import logging
from app.core.resources import ResourceManager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Debugger")

def inspect_database():
    print("\n🕵️‍♂️ STARTING DATABASE INSPECTION...")
    
    client = ResourceManager.get_chroma_client()
    try:
        collection = client.get_collection("pdf_rag_charts")
    except Exception as e:
        print(f"❌ CRITICAL: Chart collection not found. {e}")
        return

    count = collection.count()
    print(f"📊 Total Charts Indexed: {count}")
    
    if count == 0:
        print("⚠️ Database is empty. Ingestion failed completely.")
        return

    # 1. DUMP ALL CONTENT (To verify if Figure 6.18 exists)
    print("\n--- 1. CONTENT DUMP (Sorted by Page) ---")
    data = collection.get(include=["metadatas", "documents"])
    
    # Zip and sort by page number
    items = list(zip(data["ids"], data["metadatas"], data["documents"]))
    # Handle cases where page_no might be string '?'
    items.sort(key=lambda x: int(x[1].get("page_no", 0)) if isinstance(x[1].get("page_no"), int) else 9999)

    found_figure_keyword = False

    for id, meta, doc in items:
        page = meta.get('page_no', '?')
        snippet = doc.replace('\n', ' ')[:100] # First 100 chars
        print(f"Page {page:<4} | ID: {id[-6:]} | {snippet}...")
        
        # Check if the text actually contains 'Figure'
        if "figure 6.18" in doc.lower():
            found_figure_keyword = True
            print(f"   ✅ MATCH FOUND: 'Figure 6.18' IS in the text of this chunk!")

    if not found_figure_keyword:
        print("\n⚠️ DIAGNOSIS: The text 'Figure 6.18' does NOT exist in any chart description.")
        print("   Reason: The Vision model described the *pixels* (lines/shapes) but didn't read the caption text.")

    # 2. SIMULATE RETRIEVAL (To see why the query fails)
    query = "In Figure 6.18, describe the behavior of the Ratio RSI indicator at Point B"
    print(f"\n--- 2. SIMULATING QUERY: '{query}' ---")
    
    model = ResourceManager.get_embedding_model()
    q_emb = model.encode(query, normalize_embeddings=True).tolist()
    
    results = collection.query(
        query_embeddings=[q_emb],
        n_results=5, # Look at top 5 candidates
        include=["documents", "metadatas", "distances"]
    )
    
    print(f"{'Rank':<5} | {'Score (Dist)':<12} | {'Page':<5} | {'Content Snippet'}")
    print("-" * 60)
    
    ids = results["ids"][0]
    dists = results["distances"][0]
    docs = results["documents"][0]
    metas = results["metadatas"][0]

    for i in range(len(ids)):
        # Distance 0 is perfect match, 1 is opposite. Lower is better.
        dist = dists[i]
        page = metas[i].get("page_no")
        text = docs[i][:60].replace('\n', ' ')
        print(f"#{i+1:<4} | {dist:.4f}       | {page:<5} | {text}...")

if __name__ == "__main__":
    inspect_database()