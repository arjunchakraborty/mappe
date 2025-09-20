from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, List, Tuple
import csv

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress

from .embeddings.provider import SentenceTransformerProvider
from .loaders.pdf import discover_pdfs, read_pdf_text
from .store.chroma_store import ChromaConfig, ChromaVectorStore
from .integrations.shopify.stats_agent import ShopifyStatsAgentMock, ShopifyStatsConfig
from .text.chunk import split_text
from .llm import (
    RAGClient,
    RAGConfig,
    AnalyticsClient,
    OpenAIProvider,
    OpenAIConfig,
    OllamaProvider,
    OllamaConfig,
)


app = typer.Typer(help="Load PDFs into a Chroma vector database.")
shopify_app = typer.Typer(help="Shopify integrations and tools")
llm_app = typer.Typer(help="LLM-powered RAG and analytics")
console = Console()


@app.command()
def ingest(
    input_path: str = typer.Argument(
        ..., help="Path to a top-level folder containing PDFs (recursively discovered)"
    ),
    persist_dir: str = typer.Option(".chroma", help="Chroma persistence directory"),
    collection: str = typer.Option("mappe-collection", help="Chroma collection name"),
    model_name: str = typer.Option(
        "sentence-transformers/all-MiniLM-L6-v2", help="SentenceTransformers model to use for embeddings"
    ),
    chunk_size: int = typer.Option(800, help="Chunk size in characters"),
    chunk_overlap: int = typer.Option(120, help="Overlap between chunks in characters"),
    extractor: str = typer.Option("pypdf", help="PDF text extractor: 'pypdf' or 'pdfminer'"),
    tag_root: Optional[str] = typer.Option(
        None,
        help="Root folder to derive tags from. Only folders under this root are used as tags.",
    ),
) -> None:
    """Ingest PDFs into a local Chroma vector database from a single root folder."""
    load_dotenv()

    pdf_paths = discover_pdfs(input_path)
    print(pdf_paths)
    if not pdf_paths:
        console.print(f"[red]No PDF files found at: {input_path}[/red]")
        raise typer.Exit(code=1)

    embedder = SentenceTransformerProvider(model_name=model_name)
    store = ChromaVectorStore(ChromaConfig(persist_directory=persist_dir, collection=collection))

    total_chunks = 0
    with Progress() as progress:
        task = progress.add_task("Processing PDFs", total=len(pdf_paths))
        # Determine base directory for deriving folder tags
        input_path_obj = Path(input_path)
        default_base = input_path_obj if input_path_obj.is_dir() else input_path_obj.parent
        default_base = default_base.resolve()
        tags_base_dir = Path(tag_root).resolve() if tag_root else default_base

        for pdf in pdf_paths:
            pdf_path = Path(pdf).resolve()
            full_text, _ = read_pdf_text(pdf_path, extractor=extractor)
            chunks = split_text(full_text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
            if not chunks:
                progress.advance(task)
                continue

            embeddings = embedder.embed_texts(chunks)
            # Build tags from folder names relative to input root (fallback to immediate parent)
            tags: list[str] = []
            try:
                rel_parent = pdf_path.parent.relative_to(tags_base_dir)
                tags = [part for part in rel_parent.parts if part]
            except Exception:
                # If the file is not under the tag root, do not assign tags
                tags = []

            # Chroma (some versions/backends) require scalar metadata values; store tags as a single string
            tags_value = "|".join(tags) if tags else None
            metadatas = [
                {
                    "source": str(pdf_path),
                    "chunk_index": str(i),
                    "tags": tags_value,
                    "extractor": extractor,
                    "embedding_model": model_name,
                }
                for i in range(len(chunks))
            ]
            ids = [f"{Path(pdf).stem}-{i}" for i in range(len(chunks))]
            store.add_texts(texts=chunks, embeddings=embeddings, metadatas=metadatas, ids=ids)
            total_chunks += len(chunks)
            progress.advance(task)

    console.print(f"[green]Ingestion completed. Added {total_chunks} chunks to collection '{collection}'.[/green]")


def _parse_int_list(csv_str: str) -> List[int]:
    return [int(x.strip()) for x in csv_str.split(",") if x.strip()]


@app.command()
def preview(
    input_path: str = typer.Argument(..., help="Path to a PDF file or directory"),
    sizes: str = typer.Option("800", help="Comma-separated chunk sizes, e.g. '400,800,1200'"),
    overlaps: str = typer.Option("120", help="Comma-separated overlaps, e.g. '80,120,200'"),
    extractor: str = typer.Option("pypdf", help="PDF text extractor: 'pypdf' or 'pdfminer'"),
    csv_out: Optional[str] = typer.Option(None, help="Optional path to write CSV results"),
) -> None:
    """Preview chunk counts and lengths for chunk size/overlap combinations."""
    pdf_paths = discover_pdfs(input_path)
    if not pdf_paths:
        console.print(f"[red]No PDF files found at: {input_path}[/red]")
        raise typer.Exit(code=1)

    size_list = _parse_int_list(sizes)
    overlap_list = _parse_int_list(overlaps)
    results: List[Tuple[str, int, int, int, float]] = []

    with Progress() as progress:
        task = progress.add_task("Analyzing PDFs", total=len(pdf_paths) * (len(size_list) * len(overlap_list)))
        for pdf in pdf_paths:
            full_text, _ = read_pdf_text(pdf, extractor=extractor)
            for size in size_list:
                for ov in overlap_list:
                    chunks = split_text(full_text, chunk_size=size, chunk_overlap=ov)
                    num_chunks = len(chunks)
                    avg_len = (sum(len(c) for c in chunks) / num_chunks) if num_chunks else 0.0
                    results.append((str(pdf), size, ov, num_chunks, avg_len))
                    progress.advance(task)

    # Print a compact table
    console.print("\n[bold]Chunking preview results[/bold]")
    for file_path, size, ov, num_chunks, avg_len in results:
        console.print(f"{file_path}  size={size} overlap={ov}  chunks={num_chunks}  avg_len={avg_len:.1f}")

    if csv_out:
        out_path = Path(csv_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["file", "chunk_size", "chunk_overlap", "num_chunks", "avg_length"])
            for row in results:
                writer.writerow(row)
        console.print(f"[green]Wrote CSV: {out_path}[/green]")


@app.command()
def query(
    question: str = typer.Argument(..., help="Natural language question to search for"),
    persist_dir: str = typer.Option(".chroma", help="Chroma persistence directory"),
    collection: str = typer.Option("pdf_chunks", help="Chroma collection name"),
    model_name: str = typer.Option(
        "sentence-transformers/all-MiniLM-L6-v2", help="SentenceTransformers model to use for embeddings"
    ),
    n_results: int = typer.Option(5, help="Number of results to return"),
    tags_contains: Optional[str] = typer.Option(None, help="Filter: substring to search in tags string"),
    show_embeddings: bool = typer.Option(False, help="Include and print result embeddings"),
) -> None:
    """Embed a question and retrieve top matching chunks with metadata."""
    embedder = SentenceTransformerProvider(model_name=model_name)
    store = ChromaVectorStore(ChromaConfig(persist_directory=persist_dir, collection=collection))

    q_emb = embedder.embed_texts([question])
    where = {"tags": {"$contains": tags_contains}} if tags_contains else None
    res = store.query(query_embeddings=q_emb, n_results=n_results, where=where, include_embeddings=show_embeddings)

    docs_list = res.get("documents") or [[]]
    metas_list = res.get("metadatas") or [[]]
    dists_list = res.get("distances") or [[]]
    embs_list = res.get("embeddings") or [[]]

    if not docs_list or not docs_list[0]:
        console.print("[yellow]No results returned.[/yellow]")
        return

    docs = docs_list[0]
    metas = metas_list[0]
    dists = dists_list[0]
    embs = embs_list[0] if show_embeddings else None

    for i, (doc, meta, dist) in enumerate(zip(docs, metas, dists), start=1):
        console.print(f"\n[bold]Result {i}[/bold]  distance={dist:.4f}")
        console.print(f"source: {meta.get('source')}")
        console.print(f"tags: {meta.get('tags')}")
        console.print(f"extractor: {meta.get('extractor')}  model: {meta.get('embedding_model')}")
        console.print("--- context ---")
        console.print(doc)
        if show_embeddings and embs is not None:
            try:
                import numpy as np
                vec = np.array(embs[i-1], dtype=float)
                console.print(f"embedding shape: {vec.shape}")
                console.print(f"embedding[:8]: {vec[:8]}")
            except Exception:
                console.print(f"embedding length: {len(embs[i-1])}")


@llm_app.command("ask")
def llm_ask(
    question: str = typer.Argument(..., help="User question"),
    persist_dir: str = typer.Option(".chroma", help="Chroma persistence directory"),
    collection: str = typer.Option("mappe-collection", help="Chroma collection name"),
    model_name: str = typer.Option(
        "sentence-transformers/all-MiniLM-L6-v2", help="SentenceTransformers model for embeddings"
    ),
    n_results: int = typer.Option(5, help="Number of context chunks to retrieve"),
    tags_contains: Optional[str] = typer.Option(None, help="Filter by tags substring"),
    system_prompt: Optional[str] = typer.Option(None, help="Override system prompt"),
    temperature: float = typer.Option(0.2, help="LLM temperature"),
    max_tokens: int = typer.Option(800, help="LLM max tokens"),
    show_sources: bool = typer.Option(True, help="Print source metadata after the answer"),
    provider: str = typer.Option("openai", help="LLM provider: 'openai' or 'ollama'"),
    llm_model: Optional[str] = typer.Option(None, help="LLM model name (overrides provider default)"),
    ollama_host: Optional[str] = typer.Option(None, help="Ollama host URL, e.g. http://localhost:11434"),
) -> None:
    """Ask a question using RAG over the local Chroma vector store."""
    load_dotenv()
    # Select LLM provider
    if provider.lower() == "ollama":
        prov = OllamaProvider(OllamaConfig(model=llm_model or OllamaConfig().model, host=ollama_host))
    else:
        prov = OpenAIProvider(OpenAIConfig(model=llm_model or OpenAIConfig().model))

    rag = RAGClient(
        RAGConfig(
            persist_dir=persist_dir,
            collection=collection,
            model_name=model_name,
            n_results=n_results,
        ),
        llm=prov,
    )
    answer, info = rag.ask(
        question=question,
        n_results=n_results,
        tags_contains=tags_contains,
        system_prompt=system_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    console.print(f"\n[bold]Answer[/bold]\n{answer}")
    if show_sources and info.get("sources"):
        console.print("\n[bold]Sources[/bold]")
        for i, meta in enumerate(info["sources"], start=1):
            console.print(f"{i}. {meta.get('source')}  tags={meta.get('tags')}")


@llm_app.command("analyze")
def llm_analyze(
    business_name: str = typer.Argument(..., help="Business name loaded in MCP server"),
    dataset: str = typer.Argument(..., help="Dataset name to analyze"),
    expr: Optional[str] = typer.Option(None, help="Optional pandas query to filter rows"),
    question: Optional[str] = typer.Option(None, help="Question to answer about the data"),
    n: int = typer.Option(50, help="Max rows to include when using query"),
    provider: str = typer.Option("openai", help="LLM provider: 'openai' or 'ollama'"),
    llm_model: Optional[str] = typer.Option(None, help="LLM model name (overrides provider default)"),
    ollama_host: Optional[str] = typer.Option(None, help="Ollama host URL, e.g. http://localhost:11434"),
) -> None:
    """Run analytics via MCP server and summarize with the LLM."""
    load_dotenv()
    # Select LLM provider
    if provider.lower() == "ollama":
        prov = OllamaProvider(OllamaConfig(model=llm_model or OllamaConfig().model, host=ollama_host))
    else:
        prov = OpenAIProvider(OpenAIConfig(model=llm_model or OpenAIConfig().model))

    with AnalyticsClient(llm=prov) as ac:
        if expr:
            summary = ac.query_and_summarize(business_name, dataset, expr, question, n)
        else:
            summary = ac.describe_and_summarize(business_name, dataset, question)
    console.print(f"\n[bold]Analysis[/bold]\n{summary}")


def main() -> None:
    app()


@shopify_app.command("stats")
def shopify_stats(
    reports_dir: str = typer.Argument(..., help="Path to directory with local Shopify CSV reports (orders.csv, customers.csv, products.csv)"),
) -> None:
    agent = ShopifyStatsAgentMock(ShopifyStatsConfig(reports_dir=Path(reports_dir)))
    stats = agent.compute()
    if not stats:
        console.print("[yellow]No stats computed. Ensure CSVs are present and readable.[/yellow]")
        raise typer.Exit(code=1)
    for k, v in sorted(stats.items()):
        console.print(f"{k}: {v}")


app.add_typer(shopify_app, name="shopify")
app.add_typer(llm_app, name="llm")

if __name__ == "__main__":
    main()


