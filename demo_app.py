from __future__ import annotations

from flask import Flask
from flask import jsonify
from flask import render_template
from flask import request

from src.embedder import OllamaEmbedder
from src.llm import OllamaLLM
from src.query import build_prompt
from src.retrieval import build_where_filter
from src.retrieval import retrieve
from src.vectorstore import VectorStore


app = Flask(__name__, template_folder="templates", static_folder="static")

embedder = OllamaEmbedder()
llm = OllamaLLM()
store = VectorStore()


@app.get("/")
def index() -> str:
    return render_template("index.html", chunk_count=store.count())


@app.post("/api/ask")
def ask():
    payload = request.get_json(force=True)
    question = str(payload.get("question", "")).strip()
    if not question:
        return jsonify({"error": "Soru bos olamaz."}), 400

    top_k = int(payload.get("top_k", 5))
    retrieval_mode = str(payload.get("retrieval", "hybrid"))
    repo = str(payload.get("repo", "")).strip() or None
    chunk_type = str(payload.get("chunk_type", "all"))

    where = build_where_filter(repo=repo, chunk_type=chunk_type)
    results = retrieve(question, embedder, store, top_k=top_k, mode=retrieval_mode, where=where)
    answer = llm.generate(build_prompt(question, results))

    return jsonify(
        {
            "answer": answer,
            "sources": [serialize_source(index, result) for index, result in enumerate(results, start=1)],
        }
    )


def serialize_source(index: int, result: dict[str, object]) -> dict[str, object]:
    metadata = result["metadata"]
    return {
        "index": index,
        "path": metadata["path"],
        "start_line": metadata["start_line"],
        "end_line": metadata["end_line"],
        "symbol": metadata["symbol"],
        "chunk_type": metadata["chunk_type"],
        "distance": result.get("distance"),
        "bm25_score": result.get("bm25_score"),
        "rrf_score": result.get("rrf_score"),
        "preview": str(result["document"])[:900],
    }


if __name__ == "__main__":
    import os

    port = int(os.getenv("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
