"""Capability 4: Document Summarizer.

Accepts free text, PDF bytes, or DOCX bytes and emits a structured summary
backed by a hallucination cross-check (the validator scans the source for
the headings the LLM claims).
"""

from __future__ import annotations

import io
from pathlib import Path

from ..llm import LLMClient
from ..models import (
    CapabilityResult,
    DocumentSummaryInput,
    DocumentSummaryOutput,
)
from ..prompts import load_prompt
from ..retrieval import get_retriever
from ..validation import validate_doc_summary
from ._common import render_grounding, run_with_retry, wrap_result


def extract_text_from_pdf(data: bytes) -> str:
    from pypdf import PdfReader  # type: ignore[import-not-found]

    reader = PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        try:
            parts.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n\n".join(parts).strip()


def extract_text_from_docx(data: bytes) -> str:
    from docx import Document  # type: ignore[import-not-found]

    doc = Document(io.BytesIO(data))
    return "\n\n".join(p.text for p in doc.paragraphs if p.text).strip()


def extract_text_from_path(path: str | Path) -> str:
    p = Path(path)
    data = p.read_bytes()
    suffix = p.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(data)
    if suffix in {".docx", ".doc"}:
        return extract_text_from_docx(data)
    return data.decode("utf-8", errors="replace")


def run(inp: DocumentSummaryInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()

    snippets = get_retriever().retrieve(
        "common contract clauses governing law termination indemnity confidentiality",
        top_k=4,
    )
    grounding = render_grounding(snippets)

    # Limit very large documents to a single chunk for v1; chunked summarisation is a v2 upgrade.
    body = inp.document_text
    if len(body) > 18000:
        body = (
            body[:18000]
            + "\n\n[... document truncated for summarisation; full text was longer ...]"
        )

    user_prompt = (
        f"Filename: {inp.filename or '(none)'}\n\n"
        f"--- DOCUMENT TEXT ---\n{body}\n\n"
        f"--- GROUNDED CONTEXT (common clause patterns; do not assume they are present) ---\n{grounding}"
    )

    system = load_prompt("doc_summary")
    output, issues, retried = run_with_retry(
        llm,
        user_prompt,
        system,
        DocumentSummaryOutput,
        validator=lambda o: validate_doc_summary(inp, o),
        max_tokens=2048,
    )

    rendered = _render_markdown(output)
    return wrap_result(
        capability="doc_summary",
        output_model=output,
        snippets=snippets,
        issues=issues,
        rendered_markdown=rendered,
        retried_once=retried,
    )


def _render_markdown(out: DocumentSummaryOutput) -> str:
    lines = [
        "# Document Summary",
        "",
        "## Executive summary",
        "",
        out.executive_summary,
        "",
    ]
    if out.parties:
        lines += ["## Parties", *(f"- {p}" for p in out.parties), ""]
    if out.governing_law:
        lines += ["## Governing law", "", out.governing_law, ""]
    if out.key_clauses:
        lines.append("## Key clauses")
        for sec in out.key_clauses:
            lines.append(f"### {sec.title}")
            lines += [f"- {b}" for b in sec.bullets]
            lines.append("")
    if out.obligations:
        lines += ["## Obligations", *(f"- {o}" for o in out.obligations), ""]
    if out.termination_triggers:
        lines += [
            "## Termination triggers",
            *(f"- {t}" for t in out.termination_triggers),
            "",
        ]
    if out.red_flags:
        lines += ["## Red flags", *(f"- {r}" for r in out.red_flags), ""]
    if out.questions_for_counterparty:
        lines += [
            "## Questions to ask the counterparty",
            *(f"- {q}" for q in out.questions_for_counterparty),
            "",
        ]
    return "\n".join(lines).rstrip()
