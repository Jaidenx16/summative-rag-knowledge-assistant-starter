from typing import Any, List

import chromadb
import requests

from config import Config
from documents import DocumentChunk


def get_chroma_client():
    """Open the local Chroma database."""
    return chromadb.PersistentClient(path=Config.CHROMA_PATH)


def get_or_create_collection():
    """Get the assistant's collection, creating it if needed."""
    return get_chroma_client().get_or_create_collection(name=Config.COLLECTION_NAME)


def get_embedding(text: str) -> list[float]:
    """Turn text into an embedding with Ollama."""
    response = requests.post(
        f"{Config.OLLAMA_BASE_URL}/api/embed",
        json={"model": Config.EMBEDDING_MODEL, "input": text},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["embeddings"][0]


def seed_vector_store(chunks: List[DocumentChunk]) -> int:
    """Store chunks and their source details in Chroma."""
    if not chunks:
        return 0

    collection = get_or_create_collection()
    collection.upsert(
        ids=[chunk.id for chunk in chunks],
        documents=[chunk.text for chunk in chunks],
        metadatas=[
            {
                "source": chunk.source,
                "title": chunk.title,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ],
        embeddings=[get_embedding(chunk.text) for chunk in chunks],
    )
    return len(chunks)


def retrieve_relevant_chunks(question: str, top_k: int | None = None) -> list[dict[str, Any]]:
    """Find the closest knowledge base chunks to the question."""
    collection = get_or_create_collection()
    if collection.count() == 0:
        return []

    results = collection.query(
        query_embeddings=[get_embedding(question)],
        n_results=top_k or Config.TOP_K,
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    for text, metadata, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        chunks.append(
            {
                "text": text,
                "source": metadata["source"],
                "title": metadata["title"],
                "chunk_index": metadata["chunk_index"],
                "distance": distance,
            }
        )
    return chunks
