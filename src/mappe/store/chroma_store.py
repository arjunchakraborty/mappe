from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Any

import chromadb
from chromadb.api.models.Collection import Collection


@dataclass
class ChromaConfig:
    persist_directory: str = ".chroma"
    collection: str = "pdf_chunks"


class ChromaVectorStore:
    def __init__(self, config: Optional[ChromaConfig] = None) -> None:
        self.config = config or ChromaConfig()
        self.client = chromadb.PersistentClient(path=self.config.persist_directory)
        self.collection: Collection = self.client.get_or_create_collection(name=self.config.collection)

    def add_texts(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: Optional[List[Dict[str, str]]] = None,
        ids: Optional[List[str]] = None,
    ) -> None:
        if ids is None:
            ids = [str(i) for i in range(len(texts))]
        self.collection.add(documents=texts, embeddings=embeddings, metadatas=metadatas, ids=ids)

    def query(
        self,
        query_embeddings: List[List[float]],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        include_embeddings: bool = False,
    ) -> Dict[str, Any]:
        """Query the vector store using precomputed embeddings.

        Returns a dict with keys: ids, distances, documents, metadatas.
        """
        include = ["metadatas", "documents", "distances"]
        if include_embeddings:
            include.append("embeddings")
        return self.collection.query(
            query_embeddings=query_embeddings,
            n_results=n_results,
            where=where if where is not None else None,
            include=include,
        )


