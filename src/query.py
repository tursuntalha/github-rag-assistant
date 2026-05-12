from __future__ import annotations

import argparse
from textwrap import dedent

from .embedder import OllamaEmbedder
from .llm import OllamaLLM
from .retrieval import build_where_filter
from .retrieval import retrieve
from .vectorstore import VectorStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question about the indexed repository.")
    parser.add_argument("question", help="Natural-language question")
    parser.add_argument("--top-k", type=int, default=5, help="Number of chunks to retrieve")
    parser.add_argument("--retrieval", choices=["dense", "hybrid"], default="hybrid", help="Retrieval strategy")
    parser.add_argument("--repo", help="Filter retrieval to one repository name")
    parser.add_argument("--chunk-type", choices=["code", "doc", "all"], default="all", help="Filter by chunk type")
    parser.add_argument("--show-context", action="store_true", help="Print retrieved chunks before the answer")
    args = parser.parse_args()

    embedder = OllamaEmbedder()
    store = VectorStore()
    if store.count() == 0:
        raise SystemExit("Vector store is empty. Run ingest first.")

    where = build_where_filter(repo=args.repo, chunk_type=args.chunk_type)
    results = retrieve(args.question, embedder, store, top_k=args.top_k, mode=args.retrieval, where=where)

    if args.show_context:
        print_context(results)

    prompt = build_prompt(args.question, results)
    answer = OllamaLLM().generate(prompt)

    print("\nAnswer:\n")
    print(answer)
    print("\nSources:")
    for index, result in enumerate(results, start=1):
        metadata = result["metadata"]
        print(
            f"[{index}] {metadata['path']}:{metadata['start_line']}-{metadata['end_line']} "
            f"{metadata['symbol']} ({metadata['chunk_type']})"
        )


def build_prompt(question: str, results: list[dict[str, object]]) -> str:
    context = "\n\n---\n\n".join(
        f"{source_header(index, result)}\n{result['document']}" for index, result in enumerate(results, start=1)
    )
    return dedent(
        f"""
        Sen bir codebase QA asistanisin. Yalnizca verilen repository context'ini kullanarak cevap ver.
        Context'te olmayan bir bilgi gerekiyorsa bunu acikca soyle. Cevap Turkce olsun.
        Kod davranisini anlatirken dosya yolu ve sembol adlarini belirt.
        Cevabinda kullandigin kaynaklari [Source N] biciminde isaretle.

        Soru:
        {question}

        Repository context:
        {context}

        Cevap:
        """
    ).strip()


def source_header(index: int, result: dict[str, object]) -> str:
    metadata = result.get("metadata")
    if not isinstance(metadata, dict):
        metadata = result

    return (
        f"[Source {index}] {metadata['path']}:{metadata['start_line']}-{metadata['end_line']} "
        f"{metadata['symbol']} ({metadata['chunk_type']})"
    )


def print_context(results: list[dict[str, object]]) -> None:
    print("Retrieved context:")
    for index, result in enumerate(results, start=1):
        metadata = result["metadata"]
        distance = result.get("distance")
        distance_text = f"{float(distance):.4f}" if distance is not None else "n/a"
        rrf_score = result.get("rrf_score")
        rrf_text = f" rrf={float(rrf_score):.6f}" if rrf_score is not None else ""
        print(
            f"\n[{index}] distance={distance_text}{rrf_text} "
            f"{metadata['path']}:{metadata['start_line']}-{metadata['end_line']} {metadata['symbol']}"
        )
        print(str(result["document"])[:1200])


if __name__ == "__main__":
    main()
