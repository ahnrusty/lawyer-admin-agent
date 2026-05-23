"""Capability 2: NDA Generator."""

from __future__ import annotations

import re
from datetime import date

import frontmatter  # type: ignore[import-untyped]

from ..llm import LLMClient
from ..models import CapabilityResult, Jurisdiction, NDAInput, NDAOutput, NDAType
from ..retrieval import get_retriever
from ..validation import validate_nda
from ._common import run_skill, wrap_result

_TEMPLATE_BY_TYPE = {
    NDAType.ONE_WAY: "templates/nda_one_way.md",
    NDAType.MUTUAL: "templates/nda_mutual.md",
}

_GOVERNING_LAW_BY_JX = {
    Jurisdiction.SG: [
        "clauses/governing_law_sg.md",
        "clauses/jurisdiction_sg_courts.md",
    ],
    Jurisdiction.EW: ["clauses/governing_law_ew.md"],
    Jurisdiction.OTHER: ["clauses/governing_law_sg.md"],
}


def _load_body(rel_path: str) -> str:
    snippet = get_retriever().get_by_id(rel_path)
    if not snippet:
        raise FileNotFoundError(f"Knowledge file missing: {rel_path}")
    return snippet.text


def _strip_frontmatter(body: str) -> str:
    if body.startswith("---"):
        try:
            return frontmatter.loads(body).content.strip()
        except Exception:
            return body
    return body


def _expand_clause_markers(template_body: str) -> tuple[str, list[str]]:
    used: list[str] = []
    retriever = get_retriever()

    def _replacer(m: re.Match[str]) -> str:
        name = m.group(1).strip()
        snippet = retriever.get_by_short_id(name)
        if not snippet:
            return f"[MISSING CLAUSE: {name}]"
        used.append(snippet.source_path)
        return _strip_frontmatter(snippet.text.strip())

    expanded = re.sub(r"\{\{\s*CLAUSE:([A-Za-z0-9_]+)\s*\}\}", _replacer, template_body)
    return expanded, used


def _expand_governing_law_block(
    text: str, jurisdiction: Jurisdiction
) -> tuple[str, list[str]]:
    used: list[str] = []
    retriever = get_retriever()
    paths = _GOVERNING_LAW_BY_JX.get(
        jurisdiction, _GOVERNING_LAW_BY_JX[Jurisdiction.SG]
    )
    bodies: list[str] = []
    for p in paths:
        snip = retriever.get_by_id(p)
        if snip:
            used.append(snip.source_path)
            bodies.append(_strip_frontmatter(snip.text.strip()))
    block = "\n\n".join(bodies)
    return text.replace("{{GOVERNING_LAW_BLOCK}}", block), used


def _build_template(inp: NDAInput) -> tuple[str, list[str]]:
    rel = _TEMPLATE_BY_TYPE[inp.nda_type]
    body = _load_body(rel)
    body, used_clauses = _expand_clause_markers(body)
    body, used_gov = _expand_governing_law_block(body, inp.jurisdiction)
    return body, [rel, *used_clauses, *used_gov]


def run(inp: NDAInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    expanded_template, _used = _build_template(inp)

    snippets = get_retriever().retrieve(
        f"NDA confidentiality {inp.nda_type.value} jurisdiction {inp.jurisdiction.value}",
        top_k=3,
        filter={"jurisdiction": inp.jurisdiction.value},
    )

    effective_date = (inp.effective_date or date.today()).isoformat()
    structured_input = {
        "effective_date": effective_date,
        "disclosing_party_name": inp.disclosing_party,
        "receiving_party_name": inp.receiving_party,
        "party_a_name": inp.disclosing_party,
        "party_b_name": inp.receiving_party,
        "purpose": inp.purpose,
        "term_years": inp.duration_years,
        "non_solicit_months": 12,
        "return_destruction_days": 14,
        "governing_law": inp.jurisdiction.value,
        "nda_type": inp.nda_type.value,
        "expanded_template": expanded_template,
    }

    output, issues, retried, _meta = run_skill(
        skill_name="nda",
        structured_input=structured_input,
        retrieved_snippets=snippets,
        output_class=NDAOutput,
        validator=lambda o: validate_nda(inp, o),
        llm=llm,
        max_tokens=4096,
    )

    return wrap_result(
        capability="nda",
        output_model=output,
        snippets=snippets,
        issues=issues,
        rendered_markdown=output.markdown,
        retried_once=retried,
    )
