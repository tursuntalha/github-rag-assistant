from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Iterable
from collections.abc import Sequence

from tqdm import tqdm

from .config import settings


class OllamaError(RuntimeError):
    pass


class OllamaEmbedder:
    def __init__(self, model: str | None = None, base_url: str | None = None) -> None:
        self.model = model or settings.embed_model
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")

    def embed(self, text: str) -> list[float]:
        payload = {"model": self.model, "prompt": text}
        response = self._post_json("/api/embeddings", payload)
        embedding = response.get("embedding")
        if not isinstance(embedding, list):
            raise OllamaError(f"Ollama embedding response did not contain an embedding: {response}")
        return [float(value) for value in embedding]

    def embed_many(
        self,
        texts: Iterable[str],
        show_progress: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        items = list(texts)
        embeddings: list[list[float]] = []
        batches = [items[start : start + batch_size] for start in range(0, len(items), batch_size)]
        iterator = tqdm(batches, desc="Embedding chunks", unit="batch") if show_progress else batches

        for batch in iterator:
            embeddings.extend(self._embed_batch(batch))

        return embeddings

    def _embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        if len(texts) == 1:
            return [self.embed(texts[0])]

        try:
            response = self._post_json("/api/embed", {"model": self.model, "input": list(texts)})
        except OllamaError:
            return [self.embed(text) for text in texts]

        embeddings = response.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            return [self.embed(text) for text in texts]

        return [[float(value) for value in embedding] for embedding in embeddings]

    def _post_json(self, path: str, payload: dict[str, object]) -> dict[str, object]:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise OllamaError(f"Ollama request failed with HTTP {exc.code}: {body}") from exc
        except urllib.error.URLError as exc:
            raise OllamaError(f"Could not connect to Ollama at {self.base_url}: {exc}") from exc
