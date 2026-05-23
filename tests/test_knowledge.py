"""Knowledge-base sanity tests.

Every Markdown file under knowledge/ must:
- Parse cleanly through frontmatter.
- Have at least the minimum metadata fields for its category.
- Reference a non-empty source URL where applicable.
"""

from __future__ import annotations

import json
from pathlib import Path

import frontmatter  # type: ignore[import-untyped]
import pytest
import yaml

from lawyer_admin.config import KNOWLEDGE_DIR


def _all_md_files(subdir: str) -> list[Path]:
    d = KNOWLEDGE_DIR / subdir
    return sorted(d.rglob("*.md"))


@pytest.mark.parametrize("subdir", ["statutes", "clauses", "templates"])
def test_directory_not_empty(subdir: str) -> None:
    assert _all_md_files(subdir), f"{subdir} should contain at least one .md file"


@pytest.mark.parametrize("path", _all_md_files("statutes"))
def test_statute_frontmatter(path: Path) -> None:
    post = frontmatter.loads(path.read_text(encoding="utf-8"))
    md = post.metadata
    assert md.get("jurisdiction") in {"SG", "EW", "OTHER"}, path
    assert md.get("title"), path
    assert "source_url" in md, path  # may be empty for the OTHER fallback
    assert md.get("accessed"), path


@pytest.mark.parametrize("path", _all_md_files("clauses"))
def test_clause_frontmatter(path: Path) -> None:
    post = frontmatter.loads(path.read_text(encoding="utf-8"))
    md = post.metadata
    assert md.get("type"), path
    assert md.get("jurisdiction"), path
    assert md.get("complexity") in {"simple", "standard", "complex"}, path
    body = post.content.strip()
    assert body, f"Clause body is empty: {path}"


@pytest.mark.parametrize("path", _all_md_files("templates"))
def test_template_frontmatter(path: Path) -> None:
    post = frontmatter.loads(path.read_text(encoding="utf-8"))
    md = post.metadata
    assert md.get("template_kind"), path
    body = post.content.strip()
    assert body, f"Template body is empty: {path}"


def test_clause_count_meets_target() -> None:
    files = _all_md_files("clauses")
    assert len(files) >= 30, f"Expected >= 30 clauses, found {len(files)}"


def test_authorities_json_parses() -> None:
    data = json.loads((KNOWLEDGE_DIR / "authorities.json").read_text(encoding="utf-8"))
    assert "authorities" in data
    for auth in data["authorities"]:
        assert auth.get("name")
        assert auth.get("citation_format")
        # Some authorities might have empty url; require name and citation_format only.


def test_limitation_periods_yaml_parses() -> None:
    data = yaml.safe_load(
        (KNOWLEDGE_DIR / "limitation_periods.yaml").read_text(encoding="utf-8")
    )
    periods = data.get("periods", [])
    assert periods, "limitation_periods.yaml must list periods"
    seen_jx = {p["jurisdiction"] for p in periods}
    assert {"SG", "EW"}.issubset(seen_jx)
    for row in periods:
        assert row.get("statutory_reference")
        assert "cause_of_action" in row
        assert "years" in row  # may be None for unlimited
    assert data.get("review_offsets_days")


def test_conflicts_heuristics_yaml_parses() -> None:
    data = yaml.safe_load(
        (KNOWLEDGE_DIR / "conflicts" / "heuristics.yaml").read_text(encoding="utf-8")
    )
    for required in (
        "strip_suffixes",
        "stopwords",
        "risk_signal_types",
        "industry_tags",
    ):
        assert required in data, f"missing key: {required}"
