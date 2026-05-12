from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    root_dir: Path = Path(__file__).resolve().parents[1]
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    embed_model: str = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
    llm_model: str = os.getenv("OLLAMA_LLM_MODEL", "qwen3:14b")
    chroma_path: Path = Path(os.getenv("CHROMA_PATH", "./vectordb"))
    collection_name: str = os.getenv("CHROMA_COLLECTION", "github_repo_rag")

    def resolved_chroma_path(self) -> Path:
        if self.chroma_path.is_absolute():
            return self.chroma_path
        return self.root_dir / self.chroma_path


settings = Settings()
