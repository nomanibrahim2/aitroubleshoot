"""
NetMind AI — FAISS Embedding Service
Semantic search over analysis history using OpenAI embeddings + FAISS.
"""

import json
import os
from typing import Any

import numpy as np

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class EmbeddingService:
    """FAISS-based semantic search over past analyses."""

    def __init__(self):
        self._index = None
        self._metadata: list[dict[str, Any]] = []
        self._dimension = 1536  # text-embedding-3-small dimension
        self._index_path = settings.FAISS_INDEX_PATH
        self._is_demo = not bool(settings.OPENAI_API_KEY)

    def _ensure_index(self):
        """Lazy-initialize or load the FAISS index."""
        if self._index is not None:
            return
        try:
            import faiss
            if os.path.exists(f"{self._index_path}.index"):
                self._index = faiss.read_index(f"{self._index_path}.index")
                meta_path = f"{self._index_path}.meta.json"
                if os.path.exists(meta_path):
                    with open(meta_path) as f:
                        self._metadata = json.load(f)
                logger.info("FAISS index loaded", entries=self._index.ntotal)
            else:
                self._index = faiss.IndexFlatL2(self._dimension)
                logger.info("New FAISS index created")
        except ImportError:
            logger.warning("FAISS not available — semantic search disabled")

    async def add_document(
        self, doc_id: str, text: str, metadata: dict[str, Any]
    ) -> bool:
        """Add a document to the FAISS index."""
        self._ensure_index()
        if self._index is None:
            return False

        embedding = await self._get_embedding(text)
        if embedding is None:
            return False

        import faiss
        vector = np.array([embedding], dtype=np.float32)
        self._index.add(vector)
        self._metadata.append({"id": doc_id, **metadata})
        self._save_index()
        return True

    async def search(
        self, query: str, limit: int = 20, filters: dict | None = None
    ) -> list[dict[str, Any]]:
        """Semantic search across indexed documents."""
        self._ensure_index()
        if self._index is None or self._index.ntotal == 0:
            return []

        embedding = await self._get_embedding(query)
        if embedding is None:
            return []

        vector = np.array([embedding], dtype=np.float32)
        distances, indices = self._index.search(vector, min(limit * 2, self._index.ntotal))

        results: list[dict[str, Any]] = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0 or idx >= len(self._metadata):
                continue
            meta = self._metadata[idx]
            # Apply filters
            if filters:
                skip = False
                for key, value in filters.items():
                    if meta.get(key) != value:
                        skip = True
                        break
                if skip:
                    continue
            results.append({
                **meta,
                "relevance_score": round(float(1.0 / (1.0 + dist)), 4),
            })
            if len(results) >= limit:
                break

        return results

    async def _get_embedding(self, text: str) -> list[float] | None:
        """Get embedding vector for text."""
        if self._is_demo:
            # Return random vector for demo mode
            return list(np.random.randn(self._dimension).astype(float))

        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            response = await client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=text[:8000],
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error("Embedding generation failed", error=str(e))
            return None

    def _save_index(self):
        """Persist FAISS index and metadata to disk."""
        if self._index is None:
            return
        try:
            import faiss
            os.makedirs(os.path.dirname(self._index_path), exist_ok=True)
            faiss.write_index(self._index, f"{self._index_path}.index")
            with open(f"{self._index_path}.meta.json", "w") as f:
                json.dump(self._metadata, f)
        except Exception as e:
            logger.error("Failed to save FAISS index", error=str(e))


# Singleton
embedding_service = EmbeddingService()
