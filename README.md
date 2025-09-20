# mappe

Load PDFs, chunk text, embed with SentenceTransformers, and store in a local Chroma vector database.

## Install

python -m venv .venv
source .venv/bin/activate
pip install -e .

## Usage

mappe ingest /path/to/pdfs --persist-dir .chroma --collection pdf_chunks --model-name sentence-transformers/all-MiniLM-L6-v2 --chunk-size 800 --chunk-overlap 120

## Structure

src/mappe/
  cli.py
  loaders/pdf.py
  text/chunk.py
  embeddings/provider.py
  store/chroma_store.py
