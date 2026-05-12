from __future__ import annotations

import math
import re
from collections import Counter
from collections import defaultdict
from typing import Any

from .embedder import OllamaEmbedder
from .vectorstore import VectorStore


def build_where_filter(repo: str | None = None, chunk_type: str = "all") -> dict[str, Any] | None:
    clauses: list[dict[str, str]] = []
    if repo:
        clauses.append({"repo": repo})
    if chunk_type != "all":
        clauses.append({"chunk_type": chunk_type})

    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def retrieve(
    question: str,
    embedder: OllamaEmbedder,
    store: VectorStore,
    top_k: int = 5,
    mode: str = "hybrid",
    where: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    if mode == "dense":
        embedding = embedder.embed(question)
        return store.query(embedding, top_k=top_k, where=where)

    if mode == "hybrid":
        return hybrid_retrieve(question, embedder, store, top_k=top_k, where=where)

    raise ValueError(f"Unsupported retrieval mode: {mode}")


def hybrid_retrieve(
    question: str,
    embedder: OllamaEmbedder,
    store: VectorStore,
    top_k: int = 5,
    where: dict[str, Any] | None = None,
    pool_size: int = 30,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    dense_limit = max(top_k, pool_size)
    question_embedding = embedder.embed(question)
    dense_results = store.query(question_embedding, top_k=dense_limit, where=where)
    all_items = store.all(where=where)
    bm25_results = bm25_rank(question, all_items, limit=dense_limit)

    by_id: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = defaultdict(float)

    for rank, result in enumerate(dense_results, start=1):
        item_id = str(result["id"])
        by_id[item_id] = result
        result["dense_rank"] = rank
        scores[item_id] += 1 / (rrf_k + rank)

    for rank, result in enumerate(bm25_results, start=1):
        item_id = str(result["id"])
        if item_id not in by_id:
            by_id[item_id] = result
        by_id[item_id]["bm25_rank"] = rank
        by_id[item_id]["bm25_score"] = result["bm25_score"]
        scores[item_id] += 1 / (rrf_k + rank)

    fused = []
    for item_id, score in scores.items():
        result = dict(by_id[item_id])
        result["rrf_score"] = round(score, 6)
        fused.append(result)

    fused.sort(key=lambda item: item["rrf_score"], reverse=True)
    return fused[:top_k]


def bm25_rank(question: str, items: list[dict[str, Any]], limit: int = 30) -> list[dict[str, Any]]:
    query_tokens = tokenize(question)
    if not query_tokens or not items:
        return []

    documents = [tokenize(str(item["document"])) for item in items]
    avgdl = sum(len(document) for document in documents) / len(documents)
    doc_freq: Counter[str] = Counter()
    for document in documents:
        doc_freq.update(set(document))

    k1 = 1.5
    b = 0.75
    scores: list[tuple[float, dict[str, Any]]] = []
    for item, document in zip(items, documents, strict=False):
        if not document:
            continue
        term_freq = Counter(document)
        score = 0.0
        doc_len = len(document)

        for token in query_tokens:
            if token not in term_freq:
                continue
            idf = math.log(1 + (len(documents) - doc_freq[token] + 0.5) / (doc_freq[token] + 0.5))
            numerator = term_freq[token] * (k1 + 1)
            denominator = term_freq[token] + k1 * (1 - b + b * doc_len / avgdl)
            score += idf * numerator / denominator

        if score > 0:
            result = dict(item)
            result["distance"] = None
            result["bm25_score"] = round(score, 6)
            scores.append((score, result))

    scores.sort(key=lambda item: item[0], reverse=True)
    return [item for _, item in scores[:limit]]


def tokenize(text: str) -> list[str]:
    raw_tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+|[^\W_]+", text.lower(), flags=re.UNICODE)
    tokens: list[str] = []
    for token in raw_tokens:
        tokens.append(token)
        if "_" in token:
            tokens.extend(part for part in token.split("_") if part)
    return tokens
