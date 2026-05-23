"""Prompt-assembly token-budget tests."""

from __future__ import annotations

import json

import pytest

from lawyer_admin.models import (
    DemandLetterOutput,
    DocumentSummaryOutput,
    IntakeOutput,
    NDAOutput,
)
from lawyer_admin.skills import assemble_prompt, estimate_tokens

# Sensible per-capability budgets for the assembled prompt (system + user).
# These include retrieved context + structured input + schema. The numbers are
# intentionally generous to allow the schema bloat from Pydantic v2 nested defs.
BUDGETS = {
    "intake": 4000,
    "nda": 6500,
    "demand_letter": 5000,
    "doc_summary": 4500,
    "deadline_calc": 2500,
    "time_narrative": 2500,
    "conflict_check": 2500,
}


def _schema_text(model_class) -> str:
    return json.dumps(model_class.model_json_schema(), indent=2)


@pytest.mark.parametrize(
    "skill_name,output_class,sample_input",
    [
        (
            "intake",
            IntakeOutput,
            {
                "free_text": "Sample dispute facts.",
                "jurisdiction": "SG",
                "intake_date": "2026-05-23",
            },
        ),
        (
            "nda",
            NDAOutput,
            {
                "disclosing_party_name": "Acme Pte Ltd",
                "receiving_party_name": "Beta Co Pte Ltd",
                "purpose": "x",
                "term_years": 3,
                "jurisdiction": "SG",
                "expanded_template": "[expanded NDA template body here, brief]",
            },
        ),
        (
            "demand_letter",
            DemandLetterOutput,
            {
                "sender_name": "A",
                "recipient_name": "B",
                "amount_owed": "12,500.00",
                "deadline": "23 June 2026",
                "prejudice_basis": "WITH PREJUDICE",
                "template": "[short template body]",
            },
        ),
        (
            "doc_summary",
            DocumentSummaryOutput,
            {"filename": "x.txt", "document_text": "Short sample document text."},
        ),
    ],
)
def test_assembled_prompt_within_budget(skill_name, output_class, sample_input) -> None:
    schema = _schema_text(output_class)
    p = assemble_prompt(
        skill_name,
        sample_input,
        retrieved_context="Source: clauses/governing_law_sg.md\n\nThis Agreement is governed by Singapore law.",
        output_schema_hint=schema,
    )
    budget = BUDGETS[skill_name]
    assert (
        p.estimated_tokens < budget
    ), f"{skill_name}: estimated {p.estimated_tokens} tokens > budget {budget}"


def test_rules_appear_in_assembled_system() -> None:
    p = assemble_prompt("intake", {"free_text": "x", "jurisdiction": "SG"})
    assert "# RULES" in p.system
    assert "# SKILL: intake" in p.system


def test_user_prompt_has_input_and_schema() -> None:
    p = assemble_prompt(
        "intake",
        {"free_text": "x", "jurisdiction": "SG"},
        retrieved_context="hello",
        output_schema_hint='{"type": "object"}',
    )
    assert "# RETRIEVED CONTEXT" in p.user
    assert "# STRUCTURED INPUT" in p.user
    assert "# OUTPUT SCHEMA" in p.user


def test_estimate_tokens_is_monotonic() -> None:
    assert estimate_tokens("a" * 4) == 1
    assert estimate_tokens("a" * 100) > estimate_tokens("a" * 50)
