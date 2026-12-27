"""NAUTILUS EDGE offline maintenance copilot (RAG over manuals + twin state).

Advisory-only: answers are grounded in retrieved manual sections with
citations, abstain when nothing matches, and refuse machinery-control
requests. Fully offline — no network I/O anywhere in this package.
"""
from .copilot import MaintenanceCopilot, ExtractiveBackend, LlamaCppBackend, summarize_twin_state
from .manuals import load_corpus, chunk_markdown
from .retrieval import BM25Index, Chunk

__all__ = ["MaintenanceCopilot", "ExtractiveBackend", "LlamaCppBackend",
           "summarize_twin_state", "load_corpus", "chunk_markdown", "BM25Index", "Chunk"]
