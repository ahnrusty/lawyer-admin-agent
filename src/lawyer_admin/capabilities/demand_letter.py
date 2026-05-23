"""Capability 3: Letter of Demand."""

from __future__ import annotations

from datetime import date

import frontmatter  # type: ignore[import-untyped]

from ..llm import LLMClient
from ..models import (
    CapabilityResult,
    DemandLetterInput,
    DemandLetterOutput,
    Jurisdiction,
    PrejudiceBasis,
)
from ..prompts import load_prompt
from ..retrieval import get_retriever
from ..validation import validate_demand_letter
from ._common import render_grounding, run_with_retry, wrap_result

_TEMPLATE_BY_JX = {
    Jurisdiction.SG: "templates/letter_of_demand_sg.md",
    Jurisdiction.EW: "templates/letter_of_demand_ew.md",
    Jurisdiction.OTHER: "templates/letter_of_demand_sg.md",
}

_PREJUDICE_LABEL = {
    PrejudiceBasis.WITHOUT_PREJUDICE: "WITHOUT PREJUDICE",
    PrejudiceBasis.WITH_PREJUDICE: "WITH PREJUDICE",
    PrejudiceBasis.UNMARKED: "FORMAL DEMAND",
}


def _load_template(jurisdiction: Jurisdiction) -> str:
    rel = _TEMPLATE_BY_JX.get(jurisdiction, _TEMPLATE_BY_JX[Jurisdiction.SG])
    snip = get_retriever().get_by_id(rel)
    if not snip:
        raise FileNotFoundError(f"Demand template not found: {rel}")
    body = snip.text
    if body.startswith("---"):
        try:
            post = frontmatter.loads(body)
            body = post.content.strip()
        except Exception:
            pass
    return body


def run(inp: DemandLetterInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    template = _load_template(inp.jurisdiction)

    snippets = get_retriever().retrieve(
        f"limitation period {inp.jurisdiction.value} contract demand debt recovery",
        top_k=4,
        filter={"jurisdiction": inp.jurisdiction.value},
    )
    grounding = render_grounding(snippets)

    today = date.today().strftime("%d %B %Y")
    deadline_long = inp.deadline.strftime("%d %B %Y")
    prejudice_label = _PREJUDICE_LABEL[inp.prejudice_basis]
    reference = inp.reference_number or f"DEMAND/{date.today().strftime('%Y%m%d')}/01"

    user_prompt = (
        "Fill the following Letter of Demand template using the supplied parameters.\n\n"
        f"--- PARAMETERS ---\n"
        f"sender_name: {inp.sender_name}\n"
        f"sender_address: {inp.sender_address}\n"
        f"sender_contact: {inp.sender_contact}\n"
        f"recipient_name: {inp.recipient_name}\n"
        f"recipient_address: {inp.recipient_address}\n"
        f"letter_date: {today}\n"
        f"amount_owed: {inp.amount_owed:,.2f}\n"
        f"currency: {inp.currency}\n"
        f"description_of_obligation: {inp.description_of_obligation}\n"
        f"deadline: {deadline_long}\n"
        f"prejudice_basis: {prejudice_label}\n"
        f"reference_number: {reference}\n"
        f"facts: {inp.facts or '(none supplied)'}\n\n"
        f"--- TEMPLATE ---\n{template}\n\n"
        f"--- GROUNDED CONTEXT ---\n{grounding}"
    )

    system = load_prompt("demand_letter")
    output, issues, retried = run_with_retry(
        llm,
        user_prompt,
        system,
        DemandLetterOutput,
        validator=lambda o: validate_demand_letter(inp, o),
        max_tokens=2048,
    )

    return wrap_result(
        capability="demand_letter",
        output_model=output,
        snippets=snippets,
        issues=issues,
        rendered_markdown=output.markdown,
        retried_once=retried,
    )
