from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from ..embeddings.provider import SentenceTransformerProvider
from ..store.chroma_store import ChromaConfig, ChromaVectorStore
from .provider import LLMProvider, OpenAIProvider, OpenAIConfig
from ..mcp.client import SimpleMCPClient


@dataclass
class RAGConfig:
    persist_dir: str = ".chroma"
    collection: str = "pdf_chunks"
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    n_results: int = 5
    max_context_chars: int = 8000


class RAGClient:
    """Retrieval-augmented generation over Chroma using SentenceTransformers + LLM."""

    def __init__(
        self,
        rag_config: Optional[RAGConfig] = None,
        llm: Optional[LLMProvider] = None,
    ) -> None:
        self.config = rag_config or RAGConfig()
        self.embedder = SentenceTransformerProvider(model_name=self.config.model_name)
        self.store = ChromaVectorStore(
            ChromaConfig(persist_directory=self.config.persist_dir, collection=self.config.collection)
        )
        self.llm = llm or OpenAIProvider(OpenAIConfig())

    def _format_context(self, docs: List[str], metadatas: List[Dict[str, Any]], max_chars: int) -> str:
        pieces: List[str] = []
        total = 0
        for doc, meta in zip(docs, metadatas):
            header = f"source={meta.get('source','')} tags={meta.get('tags','')} idx={meta.get('chunk_index','')}\n"
            chunk = header + doc.strip()
            if total + len(chunk) > max_chars:
                remaining = max_chars - total
                if remaining <= 0:
                    break
                chunk = chunk[:remaining]
            pieces.append(chunk)
            total += len(chunk)
            if total >= max_chars:
                break
        return "\n\n---\n\n".join(pieces)

    def ask(
        self,
        question: str,
        n_results: Optional[int] = None,
        tags_contains: Optional[str] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 800,
    ) -> Tuple[str, Dict[str, Any]]:
        q_emb = self.embedder.embed_texts([question])
        where = {"tags": {"$contains": tags_contains}} if tags_contains else None
        results = self.store.query(
            query_embeddings=q_emb,
            n_results=n_results or self.config.n_results,
            where=where,
            include_embeddings=False,
        )

        docs_list = results.get("documents") or [[]]
        metas_list = results.get("metadatas") or [[]]
        if not docs_list or not docs_list[0]:
            return ("No relevant context found in the vector store.", {"sources": []})
        docs = docs_list[0]
        metas = metas_list[0]

        context = self._format_context(docs, metas, self.config.max_context_chars)
        sys_msg = system_prompt or (
            "You are a helpful assistant. Use ONLY the provided context. "
            "Cite sources with their file path when answering. If unsure, say you don't know."
        )
        user_content = (
            f"Question:\n{question}\n\n"
            f"Context:\n{context}"
        )
        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_content},
        ]
        answer = self.llm.generate(messages=messages, temperature=temperature, max_tokens=max_tokens)
        return answer, {"sources": metas}


@dataclass
class AnalyticsConfig:
    model: str = "gpt-4o-mini"


class AnalyticsClient:
    """Run analytics via MCP server and summarize with LLM."""

    def __init__(self, llm: Optional[LLMProvider] = None) -> None:
        self.llm = llm or OpenAIProvider(OpenAIConfig(model=AnalyticsConfig().model))
        self.mcp = SimpleMCPClient()

    def __enter__(self):
        self.mcp.connect()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.mcp.disconnect()

    def describe_and_summarize(self, business_name: str, dataset_name: str, question: Optional[str] = None) -> str:
        desc_csv = self.mcp.describe_dataset(dataset_name, business_name, include_all=True)
        sys_msg = (
            "You are a data analyst. Summarize the following pandas describe() output succinctly. "
            "If a question is provided, answer it using the stats."
        )
        user_content = f"Business: {business_name}\nDataset: {dataset_name}\nDescribe CSV:\n{desc_csv}\n\nQuestion: {question or ''}"
        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_content},
        ]
        return self.llm.generate(messages)

    def query_and_summarize(
        self,
        business_name: str,
        dataset_name: str,
        expr: str,
        question: Optional[str] = None,
        n: int = 50,
    ) -> str:
        csv_text = self.mcp.query_dataset(dataset_name, business_name, expr, n)
        sys_msg = (
            "You are a data analyst. Given the CSV rows returned by a pandas query, "
            "summarize key insights and answer the user's question."
        )
        user_content = (
            f"Business: {business_name}\nDataset: {dataset_name}\nQuery expr: {expr}\nRows (CSV):\n{csv_text}\n\n"
            f"Question: {question or ''}"
        )
        messages = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_content},
        ]
        return self.llm.generate(messages)


