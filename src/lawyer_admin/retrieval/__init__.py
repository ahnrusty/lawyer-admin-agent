"""Retrieval layer.

Public API:
    >>> from lawyer_admin.retrieval import get_retriever
    >>> r = get_retriever()
    >>> r.retrieve("Singapore limitation period for contract claim", top_k=3)

The retriever auto-selects between two backends:
1. ChromaDB + sentence-transformers (preferred when installed and importable).
2. A pure-Python TF-IDF / token-overlap fallback that is always available.

Both backends return the same `Snippet` dataclass.
"""

from .index import KnowledgeBase, Snippet, get_retriever

__all__ = ["KnowledgeBase", "Snippet", "get_retriever"]
