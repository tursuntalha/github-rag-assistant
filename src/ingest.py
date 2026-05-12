from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from .chunker import build_ignore_dirs
from .chunker import chunk_repository
from .config import settings
from .embedder import OllamaEmbedder
from .vectorstore import VectorStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Index a local or remote GitHub repository into ChromaDB.")
    parser.add_argument("repo", help="Local repository path or Git URL")
    parser.add_argument("--name", help="Repository name stored in metadata")
    parser.add_argument("--reset", action="store_true", help="Reset the Chroma collection before indexing")
    parser.add_argument("--include-tests", action="store_true", help="Include tests/ directories in the index")
    parser.add_argument("--include-examples", action="store_true", help="Include examples/ directories in the index")
    args = parser.parse_args()

    repo_path = resolve_repo(args.repo)
    repo_name = args.name or repo_path.name

    print(f"Repository: {repo_path}")
    print("Chunking files...")
    ignore_dirs = build_ignore_dirs(include_tests=args.include_tests, include_examples=args.include_examples)
    chunks = chunk_repository(repo_path, repo_name, ignore_dirs=ignore_dirs)
    if not chunks:
        raise SystemExit("No supported files found. Supported extensions: .py, .md, .rst, .txt")

    code_count = sum(1 for chunk in chunks if chunk.metadata["chunk_type"] == "code")
    doc_count = len(chunks) - code_count
    print(f"Chunks: {len(chunks)} total ({code_count} code, {doc_count} doc)")

    embedder = OllamaEmbedder()
    embeddings = embedder.embed_many([chunk.content for chunk in chunks])

    store = VectorStore()
    if args.reset:
        print("Resetting Chroma collection...")
        store.reset()

    print("Writing chunks to ChromaDB...")
    store.add_chunks(chunks, embeddings)
    print(f"Done. Collection '{settings.collection_name}' now has {store.count()} chunks.")


def resolve_repo(repo: str) -> Path:
    if repo.startswith(("http://", "https://", "git@")):
        return clone_repo(repo)

    path = Path(repo).expanduser()
    if not path.is_absolute():
        path = settings.root_dir / path
    path = path.resolve()
    if not path.exists():
        raise SystemExit(f"Repository path does not exist: {path}")
    return path


def clone_repo(url: str) -> Path:
    repo_name = _repo_name_from_url(url)
    target = settings.root_dir / "repos" / repo_name
    if target.exists():
        print(f"Using existing clone: {target}")
        return target

    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"Cloning {url} into {target}...")
    subprocess.run(["git", "clone", "--depth", "1", url, str(target)], check=True)
    return target


def _repo_name_from_url(url: str) -> str:
    parsed = urlparse(url)
    name = Path(parsed.path).name if parsed.path else Path(url).name
    if name.endswith(".git"):
        name = name[:-4]
    if not name:
        raise SystemExit(f"Could not infer repository name from URL: {url}")
    return name


if __name__ == "__main__":
    main()
