from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import settings
from .embedder import OllamaEmbedder
from .llm import OllamaLLM
from .query import build_prompt
from .retrieval import build_where_filter
from .retrieval import retrieve
from .vectorstore import VectorStore


@dataclass(frozen=True)
class EvalItem:
    id: str
    category: str
    question: str
    expected_paths: list[str]
    expected_symbols: list[str]
    reference_answer: str
    should_reject: bool = False


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate retrieval and answer quality for the repo RAG MVP.")
    parser.add_argument("--questions", default="data/eval_questions.json", help="Evaluation JSON file")
    parser.add_argument("--top-k", type=int, default=5, help="Number of retrieved chunks")
    parser.add_argument("--retrieval", choices=["dense", "hybrid"], default="hybrid", help="Retrieval strategy")
    parser.add_argument("--repo", help="Filter retrieval to one repository name")
    parser.add_argument("--chunk-type", choices=["code", "doc", "all"], default="all", help="Filter by chunk type")
    parser.add_argument("--generate", action="store_true", help="Generate answers with the configured LLM")
    parser.add_argument("--judge", action="store_true", help="Judge generated answers with the configured LLM")
    parser.add_argument("--output", default="evaluation/results.json", help="Output JSON path")
    args = parser.parse_args()

    question_path = _resolve_path(args.questions)
    output_path = _resolve_path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    items = load_items(question_path)
    embedder = OllamaEmbedder()
    store = VectorStore()
    llm = OllamaLLM() if args.generate or args.judge else None
    where = build_where_filter(repo=args.repo, chunk_type=args.chunk_type)

    rows: list[dict[str, Any]] = []
    for index, item in enumerate(items, start=1):
        print(f"[{index}/{len(items)}] {item.id}: retrieving")
        row = evaluate_item(item, embedder, store, args.top_k, args.retrieval, where)

        if args.generate and llm is not None:
            print(f"[{index}/{len(items)}] {item.id}: generating answer")
            generation_start = time.perf_counter()
            row["answer"] = llm.generate(build_prompt(item.question, row["results"]))
            row["generation_latency_s"] = round(time.perf_counter() - generation_start, 3)

        if args.judge and llm is not None and row.get("answer"):
            print(f"[{index}/{len(items)}] {item.id}: judging answer")
            judge_start = time.perf_counter()
            row["judge"] = judge_answer(llm, item, row["results"], str(row["answer"]))
            row["judge_latency_s"] = round(time.perf_counter() - judge_start, 3)

        rows.append(row)

    summary = summarize(rows, args.top_k)
    payload = {
        "top_k": args.top_k,
        "retrieval": args.retrieval,
        "question_count": len(items),
        "models": {
            "embedding": settings.embed_model,
            "llm": settings.llm_model,
        },
        "summary": summary,
        "items": rows,
    }
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"Wrote {output_path}")


def evaluate_item(
    item: EvalItem,
    embedder: OllamaEmbedder,
    store: VectorStore,
    top_k: int,
    retrieval_mode: str,
    where: dict[str, Any] | None,
) -> dict[str, Any]:
    retrieval_start = time.perf_counter()
    results = retrieve(item.question, embedder, store, top_k=top_k, mode=retrieval_mode, where=where)
    retrieval_latency = time.perf_counter() - retrieval_start

    expected = set(item.expected_paths)
    expected_symbols = set(item.expected_symbols)
    seen_expected: set[str] = set()
    relevance: list[float] = []
    for result in results:
        path = str(result["metadata"]["path"])
        symbol = str(result["metadata"].get("symbol", ""))
        score = relevance_score(path, symbol, expected, expected_symbols)
        relevance.append(score)
        if path in expected:
            seen_expected.add(path)

    hit = 1 if any(relevance) else 0
    precision = sum(relevance) / top_k
    recall = len(seen_expected) / len(expected) if expected else 0.0
    mrr = reciprocal_rank(relevance)
    ndcg = ndcg_at_k(relevance, top_k if expected else 0)

    return {
        "id": item.id,
        "category": item.category,
        "question": item.question,
        "expected_paths": item.expected_paths,
        "expected_symbols": item.expected_symbols,
        "should_reject": item.should_reject,
        "reference_answer": item.reference_answer,
        "metrics": {
            f"hit@{top_k}": hit,
            f"precision@{top_k}": round(precision, 4),
            f"recall@{top_k}": round(recall, 4),
            f"mrr@{top_k}": round(mrr, 4),
            f"ndcg@{top_k}": round(ndcg, 4),
        },
        "latency": {
            "retrieval_s": round(retrieval_latency, 3),
        },
        "results": compact_results(results),
    }


def judge_answer(
    llm: OllamaLLM,
    item: EvalItem,
    results: list[dict[str, Any]],
    answer: str,
) -> dict[str, Any]:
    context = "\n\n---\n\n".join(str(result["document"]) for result in results)
    prompt = f"""
You are evaluating a repository RAG answer. Return only valid JSON.

Scores are integers from 1 to 5.
- answer_relevance: Does the answer directly address the question?
- faithfulness: Are the answer claims supported by the retrieved context?
- context_usefulness: Is the retrieved context useful and focused for this question?
- refusal_correctness: If the question is not answerable from the repository context, does the answer correctly say that instead of hallucinating? If answerable, score whether it avoids unnecessary refusal.

Question:
{item.question}

Reference answer for orientation, not for exact wording:
{item.reference_answer}

Retrieved context:
{context}

Generated answer:
{answer}

Return JSON exactly like:
{{"answer_relevance": 1, "faithfulness": 1, "context_usefulness": 1, "refusal_correctness": 1, "notes": "short reason"}}
""".strip()
    raw = llm.generate(prompt, temperature=0.0)
    parsed = parse_json_object(raw)
    if parsed is None:
        return {"raw": raw, "parse_error": True}

    return {
        "answer_relevance": int(parsed.get("answer_relevance", 0)),
        "faithfulness": int(parsed.get("faithfulness", 0)),
        "context_usefulness": int(parsed.get("context_usefulness", 0)),
        "refusal_correctness": int(parsed.get("refusal_correctness", 0)),
        "notes": str(parsed.get("notes", "")),
    }


def summarize(rows: list[dict[str, Any]], top_k: int) -> dict[str, Any]:
    metric_keys = [f"hit@{top_k}", f"precision@{top_k}", f"recall@{top_k}", f"mrr@{top_k}", f"ndcg@{top_k}"]
    summary: dict[str, Any] = {}
    for key in metric_keys:
        values = [float(row["metrics"][key]) for row in rows]
        summary[key] = round(statistics.mean(values), 4)

    positive_rows = [row for row in rows if not row.get("should_reject")]
    negative_rows = [row for row in rows if row.get("should_reject")]
    if positive_rows:
        summary["positive_retrieval"] = {
            key: round(statistics.mean(float(row["metrics"][key]) for row in positive_rows), 4)
            for key in metric_keys
        }
        summary["positive_retrieval"]["count"] = len(positive_rows)
    if negative_rows:
        summary["negative_stress_count"] = len(negative_rows)

    summary["avg_retrieval_latency_s"] = round(statistics.mean(row["latency"]["retrieval_s"] for row in rows), 3)

    generation_values = [float(row["generation_latency_s"]) for row in rows if "generation_latency_s" in row]
    if generation_values:
        summary["avg_generation_latency_s"] = round(statistics.mean(generation_values), 3)

    judge_rows = [row["judge"] for row in rows if isinstance(row.get("judge"), dict) and not row["judge"].get("parse_error")]
    if judge_rows:
        for key in ["answer_relevance", "faithfulness", "context_usefulness", "refusal_correctness"]:
            summary[f"judge_{key}_avg_1_to_5"] = round(statistics.mean(float(row[key]) for row in judge_rows), 3)

    summary["by_category"] = summarize_by_category(rows, top_k)
    return summary


def summarize_by_category(rows: list[dict[str, Any]], top_k: int) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["category"]), []).append(row)

    result: dict[str, Any] = {}
    metric_keys = [f"hit@{top_k}", f"precision@{top_k}", f"recall@{top_k}", f"mrr@{top_k}", f"ndcg@{top_k}"]
    for category, category_rows in sorted(grouped.items()):
        category_summary: dict[str, Any] = {"count": len(category_rows)}
        for key in metric_keys:
            values = [float(row["metrics"][key]) for row in category_rows]
            category_summary[key] = round(statistics.mean(values), 4)

        judge_rows = [
            row["judge"]
            for row in category_rows
            if isinstance(row.get("judge"), dict) and not row["judge"].get("parse_error")
        ]
        if judge_rows:
            for key in ["answer_relevance", "faithfulness", "context_usefulness", "refusal_correctness"]:
                category_summary[f"judge_{key}_avg_1_to_5"] = round(
                    statistics.mean(float(row[key]) for row in judge_rows),
                    3,
                )
        result[category] = category_summary

    return result


def compact_results(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    compacted = []
    for result in results:
        metadata = result["metadata"]
        compacted.append(
            {
                "path": metadata["path"],
                "start_line": metadata["start_line"],
                "end_line": metadata["end_line"],
                "symbol": metadata["symbol"],
                "chunk_type": metadata["chunk_type"],
                "distance": round(float(result["distance"]), 4) if result.get("distance") is not None else None,
                "bm25_score": result.get("bm25_score"),
                "rrf_score": result.get("rrf_score"),
                "document": result["document"],
            }
        )
    return compacted


def relevance_score(path: str, symbol: str, expected_paths: set[str], expected_symbols: set[str]) -> float:
    path_match = path in expected_paths
    symbol_match = symbol in expected_symbols if expected_symbols else False

    if path_match and (not expected_symbols or symbol_match):
        return 1.0
    if path_match:
        return 0.75
    if symbol_match:
        return 0.5
    return 0.0


def reciprocal_rank(relevance: list[float]) -> float:
    for index, value in enumerate(relevance, start=1):
        if value:
            return 1 / index
    return 0.0


def ndcg_at_k(relevance: list[float], ideal_relevant_count: int) -> float:
    dcg = sum(value / math.log2(index + 2) for index, value in enumerate(relevance))
    ideal = sum(1 / math.log2(index + 2) for index in range(ideal_relevant_count))
    return dcg / ideal if ideal else 0.0


def parse_json_object(text: str) -> dict[str, Any] | None:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json").strip()

    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            value = json.loads(text[start : end + 1])
            return value if isinstance(value, dict) else None
        except json.JSONDecodeError:
            return None


def load_items(path: Path) -> list[EvalItem]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [
        EvalItem(
            id=str(item["id"]),
            category=str(item.get("category", "uncategorized")),
            question=str(item["question"]),
            expected_paths=list(item["expected_paths"]),
            expected_symbols=list(item.get("expected_symbols", [])),
            reference_answer=str(item["reference_answer"]),
            should_reject=bool(item.get("should_reject", False)),
        )
        for item in raw
    ]


def _resolve_path(path: str) -> Path:
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = settings.root_dir / resolved
    return resolved


if __name__ == "__main__":
    main()
