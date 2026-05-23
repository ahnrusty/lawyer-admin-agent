"""Retrieval tests. Use the deterministic TF-IDF backend so the suite has no
heavyweight model dependency."""

from __future__ import annotations

from lawyer_admin.retrieval import KnowledgeBase


def _kb() -> KnowledgeBase:
    # Force the TF-IDF backend so tests are deterministic.
    return KnowledgeBase(prefer_chroma=False)


def test_kb_loads_documents() -> None:
    kb = _kb()
    assert kb.backend_name == "tfidf"
    docs = kb.all_documents()
    # Statutes (8) + clauses (>=30) + templates (>=9) = >= 47
    assert len(docs) >= 45


def test_retrieve_singapore_limitation_for_contract() -> None:
    kb = _kb()
    snips = kb.retrieve("Singapore limitation period for contract claim", top_k=3)
    paths = [s.source_path for s in snips]
    assert any("sg_limitation_act_1959.md" in p for p in paths), paths


def test_retrieve_with_metadata_filter() -> None:
    kb = _kb()
    snips = kb.retrieve(
        "confidentiality clause",
        top_k=5,
        filter={"jurisdiction": "SG"},
    )
    for s in snips:
        # SG-specific clauses should match; ANY-jurisdiction clauses are excluded.
        assert s.metadata.get("jurisdiction") == "SG", s.source_path


def test_get_by_short_id_resolves_clause() -> None:
    kb = _kb()
    snip = kb.get_by_short_id("governing_law_sg")
    assert snip is not None
    assert "Singapore" in snip.text


def test_get_by_id_resolves_template() -> None:
    kb = _kb()
    snip = kb.get_by_id("templates/nda_one_way.md")
    assert snip is not None
    assert "NON-DISCLOSURE AGREEMENT" in snip.text.upper()


def test_grouped_by_category() -> None:
    kb = _kb()
    grouped = kb.grouped_by("category")
    assert {"statutes", "clauses", "templates"}.issubset(grouped.keys())
