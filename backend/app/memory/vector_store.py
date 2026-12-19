import hashlib
import math
import os
import re
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from pydantic import BaseModel, Field

from app.memory.chunker import chunk_text


class MemoryDocument(BaseModel):
    """Input document to chunk and store in ChromaDB."""

    title: str
    content: str
    source: str = "user"
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryMatch(BaseModel):
    """Retrieved memory chunk with similarity metadata."""

    chunk_id: str
    text: str
    title: str = ""
    source: str = ""
    distance: float = 0.0


class LocalTokenEmbeddingFunction(EmbeddingFunction[Documents]):
    """Lightweight offline embedding function using normalized word & trigram hashing."""

    def __init__(self, dims: int = 256) -> None:
        self.dims = dims

    def __call__(self, input: Documents) -> Embeddings:  # noqa: A002
        return [self._embed_one(text) for text in input]

    @staticmethod
    def name() -> str:
        return "agentflow_local_token_hash"

    def get_config(self) -> dict[str, Any]:
        return {"dims": self.dims}

    @classmethod
    def build_from_config(cls, config: dict[str, Any]) -> "LocalTokenEmbeddingFunction":
        return cls(dims=int(config.get("dims", 256)))

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dims
        words = re.findall(r"[a-z0-9]+", text.lower())
        features = list(words)
        for word in words:
            if len(word) >= 3:
                features.extend(word[i : i + 3] for i in range(len(word) - 2))

        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dims
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec


class GeminiEmbeddingFunction(EmbeddingFunction[Documents]):
    """Semantic embedding function using Google's gemini-embedding-001 model."""

    def __init__(self, api_key: str, model: str = "gemini-embedding-001") -> None:
        from google import genai

        self.client = genai.Client(api_key=api_key)
        self.model = model
        self._fallback = LocalTokenEmbeddingFunction()

    def __call__(self, input: Documents) -> Embeddings:  # noqa: A002
        try:
            response = self.client.models.embed_content(model=self.model, contents=list(input))
            return [list(item.values) for item in response.embeddings]
        except Exception:  # noqa: BLE001
            return self._fallback(input)

    @staticmethod
    def name() -> str:
        return "agentflow_gemini_embedding"

    def get_config(self) -> dict[str, Any]:
        return {"model": self.model}

    @classmethod
    def build_from_config(cls, config: dict[str, Any]) -> "GeminiEmbeddingFunction":
        api_key = os.getenv("GEMINI_API_KEY", "")
        return cls(api_key=api_key, model=str(config.get("model", "gemini-embedding-001")))


class VectorMemory:
    """Persistent or in-memory ChromaDB store for document RAG and agent memory."""

    def __init__(
        self,
        persist_dir: Optional[Path | str] = None,
        collection_name: str = "agentflow_memory",
        embedding_mode: str = "auto",
    ) -> None:
        if persist_dir is not None:
            path = Path(persist_dir)
            path.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(path))
        else:
            self._client = chromadb.EphemeralClient()

        self._embedding_fn = self._select_embedding_function(embedding_mode)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )

    @staticmethod
    def _select_embedding_function(mode: str) -> EmbeddingFunction[Documents]:
        chosen = mode.strip().lower()
        gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        if chosen == "gemini" or (chosen == "auto" and gemini_key):
            return GeminiEmbeddingFunction(api_key=gemini_key)
        return LocalTokenEmbeddingFunction()

    def add_document(
        self,
        title: str,
        content: str,
        source: str = "user",
        chunk_size: int = 500,
        overlap: int = 80,
    ) -> int:
        """Chunk and store a document in ChromaDB; returns number of chunks stored."""
        chunks = chunk_text(content, chunk_size=chunk_size, overlap=overlap)
        if not chunks:
            return 0

        doc_group = str(uuid4())
        ids = [f"{doc_group}_{idx}" for idx in range(len(chunks))]
        metadatas = [
            {"title": title, "source": source, "chunk_index": idx}
            for idx in range(len(chunks))
        ]
        self._collection.add(ids=ids, documents=chunks, metadatas=metadatas)
        return len(chunks)

    def search(self, query: str, top_k: int = 4) -> list[MemoryMatch]:
        """Retrieve the top_k most relevant chunks for a query."""
        total = self._collection.count()
        if total == 0 or not query.strip():
            return []

        results = self._collection.query(
            query_texts=[query],
            n_results=min(top_k, total),
        )
        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        matches: list[MemoryMatch] = []
        for idx, chunk_id in enumerate(ids):
            meta = metas[idx] if idx < len(metas) and metas[idx] else {}
            matches.append(
                MemoryMatch(
                    chunk_id=chunk_id,
                    text=docs[idx] if idx < len(docs) else "",
                    title=str(meta.get("title", "")),
                    source=str(meta.get("source", "")),
                    distance=float(distances[idx]) if idx < len(distances) else 0.0,
                )
            )
        return matches

    def count(self) -> int:
        """Return total stored chunks."""
        return self._collection.count()
