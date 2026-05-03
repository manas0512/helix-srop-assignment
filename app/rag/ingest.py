"""
RAG ingest CLI.

Usage:
    python -m app.rag.ingest --path docs/
    python -m app.rag.ingest --path docs/ --chunk-size 512 --chunk-overlap 64

Reads markdown files, chunks them, embeds, and writes to the vector store.

TODO for candidate: implement chunking and embedding logic.
"""
import argparse
import asyncio
from pathlib import Path
import re

import chromadb
from app.llm import openrouter_client
from app.settings import settings


def chunk_markdown(text: str, chunk_size: int = 512, overlap: int = 64) -> list[str]:
    """
    Split markdown text into overlapping chunks.

    Using simple character splitting with overlap.
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
        if start >= len(text):
            break
    return chunks


def extract_metadata(file_path: Path, text: str) -> dict:
    """
    Extract metadata from a markdown file's frontmatter.

    Expected frontmatter format:
        ---
        title: Deploy Keys
        product_area: security
        tags: [keys, secrets]
        ---

    Returns a dict suitable for vector store metadata filtering.
    """
    frontmatter_match = re.match(r'^---\n(.*?)\n---\n', text, re.DOTALL)
    if not frontmatter_match:
        return {"source": file_path.name}
    
    frontmatter = frontmatter_match.group(1)
    metadata = {"source": file_path.name}
    
    for line in frontmatter.split('\n'):
        if ':' in line:
            key, value = line.split(':', 1)
            key = key.strip()
            value = value.strip()
            if value.startswith('[') and value.endswith(']'):
                # tags: [a, b]
                value = [v.strip().strip('"\'') for v in value[1:-1].split(',')]
            metadata[key] = value
    
    return metadata


async def ingest_directory(docs_path: Path, chunk_size: int, chunk_overlap: int) -> None:
    """
    Ingest all .md files from docs_path into the vector store.
    """
    llm_client = openrouter_client()
    client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
    collection = client.get_or_create_collection(name="helix_docs")
    
    for md_file in docs_path.glob("*.md"):
        text = md_file.read_text()
        metadata = extract_metadata(md_file, text)
        
        # Remove frontmatter from text
        text = re.sub(r'^---\n.*?\n---\n', '', text, flags=re.DOTALL).strip()
        
        chunks = chunk_markdown(text, chunk_size, chunk_overlap)
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{md_file.stem}_{i}"
            response = await llm_client.embeddings.create(
                input=chunk,
                model=settings.embedding_model
            )
            embedding = response.data[0].embedding
            
            collection.add(
                ids=[chunk_id],
                embeddings=[embedding],
                documents=[chunk],
                metadatas=[{**metadata, "chunk_index": i}]
            )
    
    print(f"Ingested {len(collection.get()['ids'])} chunks")

def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest docs into the vector store")
    parser.add_argument("--path", type=Path, required=True, help="Directory containing .md files")
    parser.add_argument("--chunk-size", type=int, default=512)
    parser.add_argument("--chunk-overlap", type=int, default=64)
    args = parser.parse_args()

    asyncio.run(ingest_directory(args.path, args.chunk_size, args.chunk_overlap))


if __name__ == "__main__":
    main()
