"""Persistent ChromaDB vector store backed by FastEmbed (Option B).

Uses `BAAI/bge-small-en-v1.5` via FastEmbed for both offline indexing and
cloud query embedding so tokenizer, pooling, normalization, and quantization
remain identical across environments.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import chromadb
from fastembed import TextEmbedding

from src.config.settings import settings

# Standard BGE retrieval instruction prefix for queries ONLY (not passages)
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def _prepare_chroma_path(read_path: Path, working_dir: str) -> Path:
    """Optionally copy immutable ChromaDB bundle to a writable ephemeral dir."""
    if not working_dir:
        read_path.mkdir(parents=True, exist_ok=True)
        return read_path
    dst = Path(working_dir)
    if not dst.exists() and read_path.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(read_path, dst)
    dst.mkdir(parents=True, exist_ok=True)
    return dst


class VectorStore:
    def __init__(
        self,
        db_path: Path | None = None,
        collection_name: str | None = None,
        model_name: str | None = None,
        working_dir: str | None = None,
    ) -> None:
        self.source_db_path = db_path or settings.chroma_db_path
        self.collection_name = collection_name or settings.chroma_collection_name
        self.model_name = model_name or settings.embedding_model
        self.working_dir = settings.chroma_working_dir if working_dir is None else working_dir
        self._embedder: TextEmbedding | None = None
        self._client: chromadb.PersistentClient | None = None
        self._collection = None

    @property
    def embedder(self) -> TextEmbedding:
        if self._embedder is None:
            self._embedder = TextEmbedding(model_name=self.model_name)
        return self._embedder

    @property
    def collection(self):
        if self._collection is None:
            active_path = _prepare_chroma_path(self.source_db_path, self.working_dir)
            self._client = chromadb.PersistentClient(path=str(active_path))
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = list(self.embedder.embed(texts))
        return [v.tolist() for v in vectors]

    def embed_query(self, query: str) -> list[float]:
        prefixed = f"{BGE_QUERY_PREFIX}{query.strip()}"
        vec = next(iter(self.embedder.embed([prefixed])))
        return vec.tolist()

    def rebuild_index(self, chunks: list[dict[str, Any]], batch_size: int = 64) -> dict[str, Any]:
        """Reset and populate ChromaDB collection in batches."""
        active_path = _prepare_chroma_path(self.source_db_path, "")
        self._client = chromadb.PersistentClient(path=str(active_path))
        try:
            self._client.delete_collection(name=self.collection_name)
        except Exception:
            pass
        self._collection = self._client.create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        total = len(chunks)
        dim = 0
        sample_norm = 0.0
        for i in range(0, total, batch_size):
            batch = chunks[i : i + batch_size]
            ids = [c["chunk_id"] for c in batch]
            docs = [c["text"] for c in batch]
            metas = [c["metadata"] for c in batch]
            embeddings = self.embed_documents(docs)
            if i == 0 and embeddings:
                dim = len(embeddings[0])
                sample_norm = round(sum(x * x for x in embeddings[0]) ** 0.5, 6)
            self._collection.add(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings)

        config = {
            "provider": "fastembed",
            "model_name": self.model_name,
            "dimension": dim,
            "pooling": "cls (FastEmbed BGE default)",
            "normalized": abs(sample_norm - 1.0) < 0.01,
            "sample_l2_norm": sample_norm,
            "distance_metric": "cosine",
            "query_instruction_prefix": BGE_QUERY_PREFIX,
            "collection_name": self.collection_name,
            "chunk_count": total,
        }
        cfg_path = settings.artifacts_dir / "embedding_config.json"
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        return config

    def search(
        self,
        query: str,
        top_k: int = 5,
        year: int | None = None,
        doc_type: str | None = None,
    ) -> list[dict[str, Any]]:
        where_clauses: list[dict[str, Any]] = []
        if year is not None:
            where_clauses.append({"year": int(year)})
        if doc_type is not None:
            where_clauses.append({"doc_type": str(doc_type)})

        where: dict[str, Any] | None = None
        if len(where_clauses) == 1:
            where = where_clauses[0]
        elif len(where_clauses) > 1:
            where = {"$and": where_clauses}

        q_vec = self.embed_query(query)
        result = self.collection.query(
            query_embeddings=[q_vec],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        dists = result.get("distances", [[]])[0]
        ids = result.get("ids", [[]])[0]

        hits: list[dict[str, Any]] = []
        for cid, doc, meta, dist in zip(ids, docs, metas, dists):
            hits.append({
                "chunk_id": cid,
                "score": round(1.0 - float(dist), 4),
                "text": doc,
                "metadata": meta,
            })
        return hits
