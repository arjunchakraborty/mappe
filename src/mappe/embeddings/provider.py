from __future__ import annotations

from typing import Iterable, List

from sentence_transformers import SentenceTransformer


class SentenceTransformerProvider:
    """Embedding provider using SentenceTransformers.

    Loads a model once and exposes a simple batch embedding API.
    """

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model_name: str = model_name
        self.model: SentenceTransformer = SentenceTransformer(model_name)

    def embed_texts(self, texts: Iterable[str], batch_size: int = 64) -> List[List[float]]:
        """Embed an iterable of texts into dense vectors.

        Args:
            texts: The input texts to embed.
            batch_size: Batch size for model inference.

        Returns:
            A list of embeddings, one per input text.
        """
        # Force numpy output for consistent conversion to Python lists
        embeddings = self.model.encode(list(texts), batch_size=batch_size, convert_to_numpy=True)
        # embeddings is typically a 2D numpy array; .tolist() ensures List[List[float]]
        return embeddings.tolist()


