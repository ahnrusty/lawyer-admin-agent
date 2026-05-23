"""Capability 2: NDA Generator."""

from __future__ import annotations

import re
from datetime import date

import frontmatter  # type: ignore[import-untyped]

from ..llm import LLMClient
from ..models import CapabilityResult, Jurisdiction, NDAInput, NDAOutput, NDAType
from ..prompts import load_prompt
from ..retrieval import get_retriever
from ..validation import validate_nda
from ._common import render_grounding, run_with_retry, wrap_result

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
    Jurisdiction.OTHER: ["clauses/governing_law_sg.md"],  # fallback
}


def _load_template_body(rel_path: str) -> str:
    snippet = get_retriever().get_by_id(rel_path)
    if not snippet:
        raise FileNotFoundError(f"Template not found in knowledge base: {rel_path}")
    # Body excludes frontmatter — already handled by the loader.
    return snippet.text


def _expand_clause_markers(template_body: str) -> tuple[str, list[str]]:
    """Replace {{CLAUSE:name}} markers with the corresponding clause body."""
    used: list[str] = []
    retriever = get_retriever()

    def _replacer(m: re.Match[str]) -> str:
        name = m.group(1).strip()
        snippet = retriever.get_by_short_id(name)
        if not snippet:
            return f"[MISSING CLAUSE: {name}]"
        used.append(snippet.source_path)
        # Strip any frontmatter-leftover heading from clause body
        body = snippet.text.strip()
        if body.startswith("---"):
            try:
                post = frontmatter.loads(body)
                body = post.content.strip()
            except Exception:
                pass
        return body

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
    bodies = []
    for p in paths:
        snip = retriever.get_by_id(p)
        if snip:
            used.append(snip.source_path)
            body = snip.text.strip()
            if body.startswith("---"):
                try:
                    post = frontmatter.loads(body)
                    body = post.content.strip()
                except Exception:
                    pass
            bodies.append(body)
    block = "\n\n".join(bodies)
    return text.replace("{{GOVERNING_LAW_BLOCK}}", block), used


def _build_template(inp: NDAInput) -> tuple[str, list[str]]:
    rel = _TEMPLATE_BY_TYPE[inp.nda_type]
    body = _load_template_body(rel)
    body, used_clauses = _expand_clause_markers(body)
    body, used_gov = _expand_governing_law_block(body, inp.jurisdiction)
    return body, [rel, *used_clauses, *used_gov]


def run(inp: NDAInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    expanded_template, used_paths = _build_template(inp)

    snippets = get_retriever().retrieve(
        f"NDA confidentiality {inp.nda_type.value} jurisdiction {inp.jurisdiction.value}",
        top_k=4,
        filter={"jurisdiction": inp.jurisdiction.value},
    )
    grounding = render_grounding(snippets)

    effective_date = (inp.effective_date or date.today()).isoformat()

    user_prompt = (
        "Fill the following NDA template with the supplied parameters.\n\n"
        f"--- PARAMETERS ---\n"
        f"effective_date: {effective_date}\n"
        f"disclosing_party_name: {inp.disclosing_party}\n"
        f"disclosing_party_address: [provided in execution block]\n"
        f"receiving_party_name: {inp.receiving_party}\n"
        f"receiving_party_address: [provided in execution block]\n"
        f"party_a_name: {inp.disclosing_party}\n"
        f"party_a_address: [provided in execution block]\n"
        f"party_b_name: {inp.receiving_party}\n"
        f"party_b_address: [provided in execution block]\n"
        f"purpose: {inp.purpose}\n"
        f"term_years: {inp.duration_years}\n"
        f"non_solicit_months: 12\n"
        f"return_destruction_days: 14\n"
        f"governing_law: {inp.jurisdiction.value}\n\n"
        f"--- TEMPLATE (already expanded with clause and governing-law blocks) ---\n"
        f"{expanded_template}\n\n"
        f"--- GROUNDED CONTEXT ---\n{grounding}"
    )

    system = load_prompt("nda")
    output, issues, retried = run_with_retry(
        llm,
        user_prompt,
        system,
        NDAOutput,
        validator=lambda o: validate_nda(inp, o),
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
