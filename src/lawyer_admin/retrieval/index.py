"""Knowledge base loader and retrieval index.

Walks `src/lawyer_admin/knowledge/{statutes,clauses,templates}` and builds an
in-memory list of documents. Each document carries metadata that callers can
filter on (jurisdiction, type, tags).

Two backends:
  - `ChromaBackend`: persistent ChromaDB + sentence-transformers embeddings.
    Used when both libraries import cleanly. Index lives on disk under
    `knowledge/.chroma/` so subsequent runs skip embedding work.
  - `TfidfBackend`: pure-Python TF-IDF with cosine similarity. Always works.

The dispatch logic is intentionally simple. If the heavyweight backend fails
for any reason (import, model download, disk write), we silently fall back to
TF-IDF. This keeps the demo running on a clean machine even before the user
has installed everything.
"""

from __future__ import annotations

import logging
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import frontmatter  # type: ignore[import-untyped]

from ..config import KNOWLEDGE_DIR, load_settings

log = logging.getLogger(__name__)


@dataclass
class Snippet:
    source_path: str
    title: str
    text: str
    metadata: dict[str, Any]
    score: float = 0.0

    def short_id(self) -> str:
        return Path(self.source_path).stem


# ---------------------------------------------------------------------------
# Document loading
# ---------------------------------------------------------------------------


_KB_SUBDIRS = ("statutes", "clauses", "templates")


def _walk_knowledge() -> list[dict[str, Any]]:
    """Load every Markdown file under the knowledge subdirs into a doc dict."""
    docs: list[dict[str, Any]] = []
    for sub in _KB_SUBDIRS:
        d = KNOWLEDGE_DIR / sub
        if not d.exists():
            continue
        for path in sorted(d.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            post = frontmatter.loads(text)
            md = dict(post.metadata)
            body = post.content.strip()
            title = md.get("title") or md.get("type") or path.stem
            rel = str(path.relative_to(KNOWLEDGE_DIR))
            md["category"] = sub
            md["filename"] = path.name
            docs.append(
                {
                    "source_path": rel,
                    "title": str(title),
                    "body": body,
                    "metadata": md,
                }
            )
    return docs


# ---------------------------------------------------------------------------
# TF-IDF fallback
# ---------------------------------------------------------------------------


_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]+")
_STOPWORDS = {
    "the",
    "a",
    "an",
    "and",
    "or",
    "of",
    "to",
    "in",
    "on",
    "for",
    "by",
    "with",
    "as",
    "is",
    "are",
    "be",
    "this",
    "that",
    "any",
    "all",
    "shall",
    "will",
    "may",
}


def _tokenise(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text) if t.lower() not in _STOPWORDS]


class TfidfBackend:
    """Pure-Python TF-IDF retriever. Deterministic, no external deps."""

    def __init__(self, docs: list[dict[str, Any]]):
        self.docs = docs
        self.tokenised: list[list[str]] = [_tokenise(d["body"]) for d in docs]
        self.tf: list[Counter[str]] = [Counter(toks) for toks in self.tokenised]
        df: Counter[str] = Counter()
        for toks in self.tokenised:
            for tok in set(toks):
                df[tok] += 1
        self.idf = {
            tok: math.log(1.0 + len(docs) / (1 + dfreq)) for tok, dfreq in df.items()
        }
        self.norms = []
        for tf in self.tf:
            n = math.sqrt(
                sum((freq * self.idf.get(tok, 0.0)) ** 2 for tok, freq in tf.items())
            )
            self.norms.append(n or 1.0)

    def search(
        self,
        query: str,
        top_k: int,
        filter: dict[str, Any] | None = None,
    ) -> list[Snippet]:
        q_tokens = _tokenise(query)
        if not q_tokens:
            return []
        q_tf = Counter(q_tokens)
        q_norm = (
            math.sqrt(
                sum((freq * self.idf.get(tok, 0.0)) ** 2 for tok, freq in q_tf.items())
            )
            or 1.0
        )
        scores: list[tuple[float, int]] = []
        for i, doc in enumerate(self.docs):
            if filter and not _matches_filter(doc["metadata"], filter):
                continue
            dot = 0.0
            for tok, qfreq in q_tf.items():
                idf = self.idf.get(tok, 0.0)
                dfreq = self.tf[i].get(tok, 0)
                dot += (qfreq * idf) * (dfreq * idf)
            sim = dot / (self.norms[i] * q_norm)
            if sim > 0.0:
                scores.append((sim, i))
        scores.sort(key=lambda s: -s[0])
        return [
            Snippet(
                source_path=self.docs[i]["source_path"],
                title=self.docs[i]["title"],
                text=self.docs[i]["body"],
                metadata=self.docs[i]["metadata"],
                score=float(score),
            )
            for score, i in scores[:top_k]
        ]


def _matches_filter(metadata: dict[str, Any], flt: dict[str, Any]) -> bool:
    for key, expected in flt.items():
        actual = metadata.get(key)
        if isinstance(expected, list):
            # match if any of the expected values match
            if isinstance(actual, list):
                if not set(actual) & set(expected):
                    return False
            else:
                if actual not in expected:
                    return False
        else:
            if isinstance(actual, list):
                if expected not in actual:
                    return False
            elif actual != expected:
                return False
    return True


# ---------------------------------------------------------------------------
# Chroma backend (optional)
# ---------------------------------------------------------------------------


class ChromaBackend:
    """ChromaDB + sentence-transformers, persisted on disk."""

    def __init__(self, docs: list[dict[str, Any]]):  # pragma: no cover - heavy
        # Import inside __init__ so missing libs cause a clean fallback.
        import chromadb  # type: ignore[import-not-found]
        from chromadb.utils import embedding_functions  # type: ignore[import-not-found]

        settings = load_settings()
        settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(settings.chroma_persist_dir),
        )
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model_name,
        )
        self.collection = self.client.get_or_create_collection(
            name="lawyer_admin_kb",
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )
        self._docs_by_id = {d["source_path"]: d for d in docs}
        self._maybe_index(docs)

    def _maybe_index(self, docs: list[dict[str, Any]]) -> None:  # pragma: no cover
        existing = self.collection.count()
        if existing == len(docs):
            return
        # rebuild on count mismatch (cheap for ~50 docs)
        if existing > 0:
            self.collection.delete(where={"category": {"$ne": ""}})
        self.collection.add(
            ids=[d["source_path"] for d in docs],
            documents=[d["body"] for d in docs],
            metadatas=[_serialise_metadata(d["metadata"]) for d in docs],
        )

    def search(
        self,
        query: str,
        top_k: int,
        filter: dict[str, Any] | None = None,
    ) -> list[Snippet]:  # pragma: no cover - exercised live
        where = _filter_to_chroma_where(filter)
        result = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where,
        )
        snippets: list[Snippet] = []
        ids = result["ids"][0]
        distances = result.get("distances", [[]])[0]
        for i, sid in enumerate(ids):
            d = self._docs_by_id.get(sid)
            if not d:
                continue
            dist = distances[i] if i < len(distances) else 0.0
            snippets.append(
                Snippet(
                    source_path=d["source_path"],
                    title=d["title"],
                    text=d["body"],
                    metadata=d["metadata"],
                    score=float(1.0 - dist),
                )
            )
        return snippets


def _serialise_metadata(md: dict[str, Any]) -> dict[str, Any]:  # pragma: no cover
    """Chroma only accepts str/int/float/bool. Lists are joined to strings."""
    out: dict[str, Any] = {}
    for k, v in md.items():
        if isinstance(v, (str, int, float, bool)):
            out[k] = v
        elif isinstance(v, list):
            out[k] = ",".join(str(x) for x in v)
        else:
            out[k] = str(v)
    return out


def _filter_to_chroma_where(
    flt: dict[str, Any] | None,
) -> dict[str, Any] | None:  # pragma: no cover
    if not flt:
        return None
    return {k: v for k, v in flt.items() if isinstance(v, (str, int, float, bool))}


# ---------------------------------------------------------------------------
# Public façade
# ---------------------------------------------------------------------------


class KnowledgeBase:
    """Retrieve grounded snippets from the bundled knowledge base."""

    def __init__(self, prefer_chroma: bool = True) -> None:
        self.docs = _walk_knowledge()
        self._chroma: ChromaBackend | None = None
        self._tfidf = TfidfBackend(self.docs)
        if prefer_chroma:
            try:  # pragma: no cover
                self._chroma = ChromaBackend(self.docs)
                log.info("Retrieval: using ChromaBackend (%d docs).", len(self.docs))
            except Exception as exc:
                log.info(
                    "Retrieval: falling back to TF-IDF (%d docs). Reason: %s",
                    len(self.docs),
                    exc,
                )
                self._chroma = None

    @property
    def backend_name(self) -> str:
        return "chroma" if self._chroma else "tfidf"

    def all_documents(self) -> list[Snippet]:
        return [
            Snippet(
                source_path=d["source_path"],
                title=d["title"],
                text=d["body"],
                metadata=d["metadata"],
                score=1.0,
            )
            for d in self.docs
        ]

    def get_by_id(self, source_path: str) -> Snippet | None:
        for s in self.all_documents():
            if s.source_path == source_path:
                return s
        return None

    def get_by_short_id(self, short_id: str) -> Snippet | None:
        for s in self.all_documents():
            if Path(s.source_path).stem == short_id:
                return s
        return None

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter: dict[str, Any] | None = None,
    ) -> list[Snippet]:
        if self._chroma:
            try:  # pragma: no cover
                return self._chroma.search(query, top_k, filter)
            except Exception as exc:  # pragma: no cover
                log.warning("Chroma query failed (%s); using TF-IDF fallback.", exc)
        return self._tfidf.search(query, top_k, filter)

    def grouped_by(self, key: str) -> dict[str, list[Snippet]]:
        out: dict[str, list[Snippet]] = defaultdict(list)
        for s in self.all_documents():
            v = s.metadata.get(key, "_unknown")
            out[str(v)].append(s)
        return out


@lru_cache(maxsize=1)
def get_retriever(prefer_chroma: bool = True) -> KnowledgeBase:
    return KnowledgeBase(prefer_chroma=prefer_chroma)
