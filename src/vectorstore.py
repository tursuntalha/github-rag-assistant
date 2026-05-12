from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection

from .chunker import Chunk
from .config import settings


class VectorStore:
    def __init__(self, path: Path | None = None, collection_name: str | None = None) -> None:
        self.path = path or settings.resolved_chroma_path()
        self.collection_name = collection_name or settings.collection_name
        self.path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.path))
        self.collection = self._get_collection()
        self._validate_embed_model()

    def reset(self) -> None:
        try:
            self.client.delete_collection(self.collection_name)
        except Exception:
            pass
        self.collection = self._get_collection()

    def add_chunks(
        self,
        chunks: list[Chunk],
        embeddings: list[list[float]],
        batch_size: int = 256,
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")

        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            self.collection.upsert(
                ids=[chunk.id for chunk in batch],
                documents=[chunk.content for chunk in batch],
                metadatas=[chunk.metadata for chunk in batch],
                embeddings=embeddings[start : start + batch_size],
            )

    def query(
        self,
        embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        ids = result.get("ids", [[]])[0]

        return [
            {
                "id": item_id,
                "document": document,
                "metadata": metadata,
                "distance": distance,
            }
            for item_id, document, metadata, distance in zip(ids, documents, metadatas, distances, strict=False)
        ]

    def count(self) -> int:
        return self.collection.count()

    def all(self, where: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        result = self.collection.get(
            where=where,
            include=["documents", "metadatas"],
            limit=max(self.count(), 1),
        )
        return [
            {
                "id": item_id,
                "document": document,
                "metadata": metadata,
            }
            for item_id, document, metadata in zip(
                result.get("ids", []),
                result.get("documents", []),
                result.get("metadatas", []),
                strict=False,
            )
        ]

    def _get_collection(self) -> Collection:
        return self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine", "embed_model": settings.embed_model},
        )

    def _validate_embed_model(self) -> None:
        metadata = self.collection.metadata or {}
        existing_model = metadata.get("embed_model")
        if existing_model and existing_model != settings.embed_model:
            raise RuntimeError(
                "Chroma collection was created with embedding model "
                f"'{existing_model}', but current model is '{settings.embed_model}'. "
                "Run ingest with --reset or use a different CHROMA_COLLECTION."
            )
