"""Capability 3: Letter of Demand."""

from __future__ import annotations

import contextlib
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
from ..retrieval import get_retriever
from ..validation import validate_demand_letter
from ._common import run_skill, wrap_result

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
        with contextlib.suppress(Exception):
            body = frontmatter.loads(body).content.strip()
    return body


def run(inp: DemandLetterInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    template = _load_template(inp.jurisdiction)

    snippets = get_retriever().retrieve(
        f"limitation period {inp.jurisdiction.value} contract demand debt recovery",
        top_k=3,
        filter={"jurisdiction": inp.jurisdiction.value},
    )

    today = date.today().strftime("%d %B %Y")
    deadline_long = inp.deadline.strftime("%d %B %Y")
    prejudice_label = _PREJUDICE_LABEL[inp.prejudice_basis]
    reference = inp.reference_number or f"DEMAND/{date.today().strftime('%Y%m%d')}/01"

    structured_input = {
        "sender_name": inp.sender_name,
        "sender_address": inp.sender_address,
        "sender_contact": inp.sender_contact,
        "recipient_name": inp.recipient_name,
        "recipient_address": inp.recipient_address,
        "letter_date": today,
        "amount_owed": f"{inp.amount_owed:,.2f}",
        "currency": inp.currency,
        "description_of_obligation": inp.description_of_obligation,
        "deadline": deadline_long,
        "deadline_iso": inp.deadline.isoformat(),
        "prejudice_basis": prejudice_label,
        "reference_number": reference,
        "facts": inp.facts or "(none supplied)",
        "jurisdiction": inp.jurisdiction.value,
        "template": template,
    }

    output, issues, retried, _meta = run_skill(
        skill_name="demand_letter",
        structured_input=structured_input,
        retrieved_snippets=snippets,
        output_class=DemandLetterOutput,
        validator=lambda o: validate_demand_letter(inp, o),
        llm=llm,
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
