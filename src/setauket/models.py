"""Lazy local embedding; the service never downloads a model on a request."""

import hashlib
from pathlib import Path

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
EMBED_REPO = "Qdrant/bge-small-en-v1.5-onnx-Q"
EMBED_REVISION = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
EMBED_SHA256 = "51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431"


class LocalModels:
    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)
        self._embedder = None

    def install(self):
        from fastembed import TextEmbedding

        self.model_dir.mkdir(parents=True, exist_ok=True)
        from huggingface_hub import snapshot_download

        snapshot_download(repo_id=EMBED_REPO, revision=EMBED_REVISION,
                          local_dir=self.embedding_path,
                          allow_patterns=["config.json", "model_optimized.onnx", "ort_config.json",
                                          "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json",
                                          "vocab.txt"])
        self._verify_embedding()
        model = TextEmbedding(model_name=EMBED_MODEL, specific_model_path=str(self.embedding_path),
                              local_files_only=True)
        list(model.embed(["Model installation check"]))

    @property
    def embedding_path(self):
        return self.model_dir / "embeddings" / EMBED_REVISION

    def _verify_embedding(self):
        path = self.embedding_path / "model_optimized.onnx"
        if not path.exists():
            raise FileNotFoundError("Embeddings missing; run 'setauket setup'")
        with path.open("rb") as model_file:
            if hashlib.file_digest(model_file, "sha256").hexdigest() != EMBED_SHA256:
                raise ValueError("Embedding model checksum does not match the pinned revision")

    def embed(self, content: str, query: bool = False) -> list[float]:
        from fastembed import TextEmbedding

        if self._embedder is None:
            self._embedder = TextEmbedding(model_name=EMBED_MODEL, specific_model_path=str(self.embedding_path),
                                           local_files_only=True)
        result = self._embedder.query_embed([content]) if query else self._embedder.embed([content])
        return next(iter(result)).tolist()
