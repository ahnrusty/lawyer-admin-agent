"""Document summary snapshot test."""

from __future__ import annotations

from lawyer_admin.capabilities import doc_summary as cap_doc
from lawyer_admin.models import DocumentSummaryInput

SOURCE = """\
SERVICES AGREEMENT

This Services Agreement is between Alpha Pte Ltd and Beta Co Ltd.

1. Confidentiality. The parties agree to keep all information confidential.
2. Termination. Either party may terminate on 30 days written notice.
3. Indemnity. Alpha indemnifies Beta against third-party IP claims.
4. Governing Law. The laws of Singapore.
"""


def test_doc_summary_runs_with_canned_llm(fake_llm) -> None:
    canned = {
        "parties": ["Alpha Pte Ltd", "Beta Co Ltd"],
        "governing_law": "Singapore",
        "key_clauses": [
            {
                "title": "Confidentiality",
                "bullets": ["Both parties keep info confidential."],
            },
            {
                "title": "Termination",
                "bullets": ["Either party 30 days written notice."],
            },
            {
                "title": "Indemnity",
                "bullets": ["Alpha indemnifies Beta against third-party IP claims."],
            },
        ],
        "obligations": ["Confidentiality is mutual."],
        "termination_triggers": ["30 days written notice."],
        "red_flags": ["No cap on liability stated."],
        "questions_for_counterparty": [
            "Can we add a liability cap?",
            "What is the duration of the confidentiality obligation?",
        ],
        "executive_summary": "Standard services agreement governed by Singapore law with mutual confidentiality and a 30-day termination right.",
    }
    llm = fake_llm(json_responses=[canned])
    res = cap_doc.run(DocumentSummaryInput(document_text=SOURCE), llm=llm)
    assert res.capability == "doc_summary"
    assert "Alpha" in res.rendered_markdown
    errs = [i for i in res.validation_issues if i.severity == "error"]
    assert errs == [], errs
