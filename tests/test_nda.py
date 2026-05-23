"""NDA capability snapshot test."""

from __future__ import annotations

from lawyer_admin.capabilities import nda as cap_nda
from lawyer_admin.models import Jurisdiction, NDAInput, NDAType


def test_nda_mutual_runs_with_canned_llm(fake_llm) -> None:
    parties_text = (
        "## 1. Definitions\n\n"
        "Confidential Information means everything reasonable.\n\n"
        "## 2. Confidentiality\n\nObligations apply.\n\n"
        "## 3. Term\n\nThree years.\n\n"
        "## 4. Return\n\nReturn or destroy.\n\n"
        "## 5. Governing Law\n\nSingapore.\n\n"
        "Acme Pte Ltd / Beta Co Pte Ltd\n"
    )
    canned = {
        "markdown": parties_text,
        "redline_summary": [
            "Set the term to 3 years.",
            "Singapore governing law applied.",
        ],
        "customisations": ["term_years=3", "jurisdiction=SG"],
    }
    llm = fake_llm(json_responses=[canned])
    res = cap_nda.run(
        NDAInput(
            nda_type=NDAType.MUTUAL,
            disclosing_party="Acme Pte Ltd",
            receiving_party="Beta Co Pte Ltd",
            purpose="exploring partnership",
            duration_years=3,
            jurisdiction=Jurisdiction.SG,
        ),
        llm=llm,
    )
    assert res.capability == "nda"
    assert "Acme" in res.rendered_markdown
    # No unfilled placeholders, all sections present
    assert all(
        i.severity != "error" for i in res.validation_issues
    ), res.validation_issues
