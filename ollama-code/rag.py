"""
rag.py - RAG functionality for the Semantic Search tool.
Uses ChromaDB to chunk, embed, and search code files.
"""

import os
from pathlib import Path

# Provide a lazy-loaded Chroma client to save startup time
_chroma_client = None

def get_chroma_client(working_dir: str):
    global _chroma_client
    if _chroma_client is None:
        import chromadb
        db_path = os.path.join(working_dir, ".ebelbaca_index")
        _chroma_client = chromadb.PersistentClient(path=db_path)
    return _chroma_client

def get_collection(working_dir: str):
    client = get_chroma_client(working_dir)
    return client.get_or_create_collection(
        name="codebase",
        metadata={"hnsw:space": "cosine"}
    )

def chunk_file(filepath: str, max_lines: int = 100) -> list[tuple[str, int]]:
    """Reads a file and returns chunks of text along with starting line numbers."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
    except Exception:
        return []
        
    chunks = []
    current_chunk = []
    start_line = 1
    
    for i, line in enumerate(lines, 1):
        current_chunk.append(line)
        if len(current_chunk) >= max_lines:
            chunks.append(("".join(current_chunk), start_line))
            current_chunk = []
            start_line = i + 1
            
    if current_chunk:
        chunks.append(("".join(current_chunk), start_line))
        
    return chunks

def index_codebase(working_dir: str, on_progress=None):
    """Scan the working directory and index all code files into Chroma."""
    import chromadb
    
    collection = get_collection(working_dir)
    
    ignore_dirs = {".git", "node_modules", ".venv", "venv", "__pycache__", ".ebelbaca_index", "dist", "build"}
    valid_exts = {".py", ".js", ".ts", ".html", ".css", ".md", ".json", ".yaml", ".yml", ".go", ".rs", ".java", ".cpp", ".c", ".h"}
    
    documents = []
    metadatas = []
    ids = []
    
    files_to_process = []
    for root, dirs, files in os.walk(working_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ignore_dirs]
        for f in files:
            _, ext = os.path.splitext(f)
            if ext.lower() in valid_exts:
                files_to_process.append(os.path.join(root, f))
                
    total_files = len(files_to_process)
    
    for i, filepath in enumerate(files_to_process, 1):
        rel_path = os.path.relpath(filepath, working_dir)
        if on_progress:
            on_progress(f"[{i}/{total_files}] Indexing {rel_path}...")
            
        chunks = chunk_file(filepath, max_lines=150)  # ~150 lines per chunk
        for chunk_idx, (chunk_text, start_line) in enumerate(chunks):
            if not chunk_text.strip():
                continue
                
            chunk_id = f"{rel_path}_{chunk_idx}"
            ids.append(chunk_id)
            documents.append(chunk_text)
            metadatas.append({
                "file": rel_path,
                "start_line": start_line
            })
            
            # Batch add to avoid huge uncommitted sizes
            if len(documents) >= 100:
                collection.upsert(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas
                )
                documents, metadatas, ids = [], [], []
                
    # Insert remaining
    if documents:
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
        
    return total_files

def semantic_search(working_dir: str, query: str, n_results: int = 5) -> str:
    """Query the codebase index and return relevant snippets."""
    try:
        import chromadb
    except ImportError:
        return "Error: chromadb is not installed. Run 'pip install chromadb' to use semantic search."
        
    db_path = os.path.join(working_dir, ".ebelbaca_index")
    if not os.path.exists(db_path):
        return "Error: Codebase index not found. RAG is available, but you need to run the '/index' command in the CLI first."
        
    collection = get_collection(working_dir)
    if collection.count() == 0:
        return "Info: The index is empty. Please run '/index' to index the codebase."
        
    results = collection.query(
        query_texts=[query],
        n_results=n_results
    )
    
    if not results or not results["documents"] or not results["documents"][0]:
        return "No relevant code found."
        
    output_lines = [f"### Semantic Search Results for: '{query}'\n"]
    
    for i, (doc, meta) in enumerate(zip(results["documents"][0], results["metadatas"][0])):
        filename = meta.get("file", "unknown")
        start = meta.get("start_line", 1)
        output_lines.append(f"--- File: {filename} (Starting at line {start}) ---")
        output_lines.append(doc.strip() + "\n")
        
    return "\n".join(output_lines)
