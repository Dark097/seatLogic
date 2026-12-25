"""Bounded in-memory Exact + Semantic query cache to protect free LLM quotas.

Memory-safe by design:
- Hard cap `MAX_CACHE_ENTRIES` (LRU eviction via OrderedDict).
- Only caches stateless rule/eligibility queries semantically so user-specific
  rank lists or preference simulations never leak across users.
"""

from __future__ import annotations

import math
import re
from collections import OrderedDict
from typing import Any

from src.config.settings import settings


def _normalize_query(query: str) -> str:
    q = re.sub(r"[^\w\s%]", " ", query.lower())
    return re.sub(r"\s+", " ", q).strip()


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


class QueryCache:
    def __init__(
        self,
        max_entries: int | None = None,
        semantic_threshold: float | None = None,
    ) -> None:
        self.max_entries = max_entries or settings.max_cache_entries
        self.semantic_threshold = semantic_threshold or settings.semantic_cache_threshold
        self._store: OrderedDict[str, dict[str, Any]] = OrderedDict()

    def _make_key(self, query: str, year: int | None = None, scope: str = "global") -> str:
        return f"{scope}|{year or 'any'}|{_normalize_query(query)}"

    def get(
        self,
        query: str,
        year: int | None = None,
        scope: str = "global",
        query_embedding: list[float] | None = None,
    ) -> dict[str, Any] | None:
        key = self._make_key(query, year, scope)
        if key in self._store:
            self._store.move_to_end(key)
            return self._store[key]["value"]

        if query_embedding is not None and scope == "global":
            best_score = 0.0
            best_key: str | None = None
            for k, entry in self._store.items():
                if entry.get("scope") != "global" or entry.get("year") != year:
                    continue
                emb = entry.get("embedding")
                if emb is None:
                    continue
                score = _cosine(query_embedding, emb)
                if score >= self.semantic_threshold and score > best_score:
                    best_score = score
                    best_key = k
            if best_key is not None:
                self._store.move_to_end(best_key)
                return self._store[best_key]["value"]

        return None

    def set(
        self,
        query: str,
        value: dict[str, Any],
        year: int | None = None,
        scope: str = "global",
        query_embedding: list[float] | None = None,
    ) -> None:
        key = self._make_key(query, year, scope)
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = {
            "value": value,
            "year": year,
            "scope": scope,
            "embedding": query_embedding,
        }
        while len(self._store) > self.max_entries:
            self._store.popitem(last=False)

    def __len__(self) -> int:
        return len(self._store)
