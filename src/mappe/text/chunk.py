from __future__ import annotations

from typing import Iterable, List


def split_text(
    text: str,
    *,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> List[str]:
    """Split text into chunks with overlap, attempting to respect sentence boundaries.

    A simple heuristic splitter: first split on double newlines, then on single newlines,
    and finally fall back to fixed-size windows with overlap.
    """
    if not text:
        return []

    # Normalize newlines
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")

    segments: List[str] = []
    for block in normalized.split("\n\n"):
        if len(block) <= chunk_size:
            segments.append(block.strip())
            continue
        for line in block.split("\n"):
            if len(line) <= chunk_size:
                segments.append(line.strip())
            else:
                # Fixed window fallback
                start = 0
                while start < len(line):
                    end = min(start + chunk_size, len(line))
                    segments.append(line[start:end].strip())
                    if end == len(line):
                        break
                    start = max(end - chunk_overlap, 0)

    # Merge adjacent small segments to better utilize chunk size
    merged: List[str] = []
    buffer = ""
    for seg in segments:
        if not seg:
            continue
        if not buffer:
            buffer = seg
            continue
        candidate = f"{buffer}\n{seg}" if buffer else seg
        if len(candidate) <= chunk_size:
            buffer = candidate
        else:
            merged.append(buffer)
            buffer = seg
    if buffer:
        merged.append(buffer)

    # Create final windows with overlap
    final_chunks: List[str] = []
    start = 0
    text_joined = "\n\n".join(merged)
    if not text_joined:
        return []
    while start < len(text_joined):
        end = min(start + chunk_size, len(text_joined))
        final_chunks.append(text_joined[start:end])
        if end == len(text_joined):
            break
        start = max(end - chunk_overlap, 0)

    return [c.strip() for c in final_chunks if c.strip()]


