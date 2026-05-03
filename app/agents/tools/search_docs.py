"""
search_docs tool — used by KnowledgeAgent.

Queries the vector store for relevant documentation chunks.
Returns chunk IDs, scores, and content so the agent can cite sources.

TODO for candidate: implement this tool.
Wire it to your chosen vector store (Chroma, LanceDB, FAISS, etc.).
"""
from dataclasses import dataclass
import chromadb
from app.llm import openrouter_client
from app.settings import settings


@dataclass
class DocChunk:
    chunk_id: str
    score: float
    content: str
    metadata: dict  # e.g. {"product_area": "security", "source": "deploy-keys.md"}


async def search_docs(query: str, k: int = 5, product_area: str | None = None) -> list[DocChunk]:
    """
    Search the vector store for top-k relevant chunks.

    Args:
        query: natural language query from the user
        k: number of chunks to return
        product_area: optional metadata filter (e.g. "security", "ci-cd")

    Returns:
        List of DocChunk ordered by descending similarity score.

    Design considerations:
    - How do you embed the query? Same model as at ingest time.
    - Do you apply a score threshold to filter low-quality results?
    - How do you format chunks for the agent? Include chunk_id so agent can cite.
    """
    chroma_client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
    collection = chroma_client.get_collection(name="helix_docs")
    
    llm_client = openrouter_client()
    response = await llm_client.embeddings.create(
        input=query,
        model=settings.embedding_model
    )
    query_embedding = response.data[0].embedding
    
    where = {"product_area": product_area} if product_area else None
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        where=where
    )
    
    chunks = []
    for i in range(len(results['ids'][0])):
        chunk = DocChunk(
            chunk_id=results['ids'][0][i],
            score=1 - results['distances'][0][i],  # Chroma returns distance, convert to similarity
            content=results['documents'][0][i],
            metadata=results['metadatas'][0][i]
        )
        chunks.append(chunk)
    
    return chunks
