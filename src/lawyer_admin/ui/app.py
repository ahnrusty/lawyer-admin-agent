"""Streamlit demo UI.

Run with `streamlit run src/lawyer_admin/ui/app.py` (or `bash scripts/demo.sh`).
"""

from __future__ import annotations

import json
from datetime import date

import streamlit as st  # type: ignore[import-not-found]

from ..capabilities import (
    conflict_check as cap_conflict,
)
from ..capabilities import (
    deadline_calc as cap_deadline,
)
from ..capabilities import (
    demand_letter as cap_demand,
)
from ..capabilities import (
    doc_summary as cap_doc_summary,
)
from ..capabilities import (
    intake as cap_intake,
)
from ..capabilities import (
    nda as cap_nda,
)
from ..capabilities import (
    time_narrative as cap_time,
)
from ..config import load_settings
from ..llm import LLMClient, estimate_cost_usd
from ..models import (
    ConflictCheckInput,
    DeadlineInput,
    DemandLetterInput,
    DocumentSummaryInput,
    ExistingMatter,
    IntakeInput,
    Jurisdiction,
    NDAInput,
    NDAType,
    NewMatter,
    PrejudiceBasis,
    TimeEntry,
    TimeNarrativeInput,
)
from ..retrieval import get_retriever

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------


def _setup_page() -> None:
    st.set_page_config(
        page_title="Lawyer Admin AI Agent",
        page_icon="⚖️",
        layout="wide",
    )


def _banner() -> None:
    st.warning(
        "**Demo only — not legal advice. Always have a qualified lawyer review output before relying on it.**",
        icon="⚠️",
    )


def _sidebar() -> tuple[str, bool, bool]:
    st.sidebar.title("Lawyer Admin AI Agent")
    use_local = st.sidebar.toggle(
        "Use local Ollama",
        value=False,
        help="Routes calls through Ollama on localhost:11434 instead of Anthropic / OpenAI.",
    )
    smart_routing = st.sidebar.toggle(
        "Smart routing (ask)",
        value=False,
        help="Single free-text input instead of the per-capability forms.",
    )
    capability = st.sidebar.radio(
        "Capability",
        options=[
            "Client intake",
            "NDA generator",
            "Letter of demand",
            "Document summary",
            "Deadline calculator",
            "Billable time narrative",
            "Conflict check",
            "About / sources",
        ],
        index=0,
        disabled=smart_routing,
    )
    s = load_settings(local_override=use_local)
    from ..models import get_profile

    profile = get_profile(s.model)
    st.sidebar.caption(f"provider: `{s.provider}` · model: `{s.model}`")
    st.sidebar.caption(f"retrieval backend: `{get_retriever().backend_name}`")
    if profile.recommended_capabilities:
        st.sidebar.caption(
            "recommended for this model: " + ", ".join(profile.recommended_capabilities)
        )
    return capability, use_local, smart_routing


def _llm_client() -> LLMClient:
    use_local = st.session_state.get("use_local", False)
    return LLMClient(load_settings(local_override=use_local))


def _show_grounding(result) -> None:
    if not result.grounding:
        return
    with st.expander(f"Grounded sources ({len(result.grounding)})", expanded=False):
        for g in result.grounding:
            score_str = f"{g.score:.3f}" if g.score is not None else ""
            st.markdown(f"**`{g.source_path}`** — {g.title} · {score_str}")
            st.code(g.snippet, language="markdown")


def _show_validation(result) -> None:
    if not result.validation_issues:
        return
    errors = [i for i in result.validation_issues if i.severity == "error"]
    warnings = [i for i in result.validation_issues if i.severity == "warning"]
    if errors:
        st.error(
            "Validation errors:\n"
            + "\n".join(f"- **{i.code}**: {i.message}" for i in errors)
        )
    if warnings:
        st.warning(
            "Validation warnings:\n"
            + "\n".join(f"- **{i.code}**: {i.message}" for i in warnings)
        )


def _show_result(result) -> None:
    tab_md, tab_json = st.tabs(["Rendered", "Structured output (JSON)"])
    with tab_md:
        if result.rendered_markdown:
            st.markdown(result.rendered_markdown)
        else:
            st.info("No rendered Markdown for this capability — see JSON tab.")
    with tab_json:
        st.json(result.output)
    _show_grounding(result)
    _show_validation(result)
    if result.retried_once:
        st.caption("Note: the LLM was re-prompted once after validation issues.")


# ---------------------------------------------------------------------------
# Capability panels
# ---------------------------------------------------------------------------


def panel_intake() -> None:
    st.header("Client intake")
    st.write(
        "Paste a prospective client's free-text description. The agent extracts "
        "parties, issue type, key dates, urgency, and next steps as a structured "
        "matter file."
    )
    with st.form("intake"):
        text = st.text_area(
            "Free text",
            value="My landlord refuses to return my deposit. Tenancy ended 3 months ago. Deposit was $4,500. I have the WhatsApp messages.",
            height=200,
        )
        jx = st.selectbox("Jurisdiction", [j.value for j in Jurisdiction], index=0)
        submitted = st.form_submit_button("Run intake")
    if submitted:
        with st.spinner("Calling LLM..."):
            result = cap_intake.run(
                IntakeInput(free_text=text, jurisdiction=Jurisdiction(jx)),
                llm=_llm_client(),
            )
        _show_result(result)
        _track_cost(result)


def panel_nda() -> None:
    st.header("NDA generator")
    with st.form("nda"):
        col1, col2 = st.columns(2)
        with col1:
            disclosing = st.text_input("Disclosing party", "Acme Pte. Ltd.")
            receiving = st.text_input("Receiving party", "Beta Co. Pte. Ltd.")
            purpose = st.text_input(
                "Purpose", "Discussing a potential commercial partnership"
            )
        with col2:
            nda_type = st.selectbox("Type", [t.value for t in NDAType], index=1)
            duration_years = st.number_input(
                "Duration (years)", min_value=1, max_value=20, value=3
            )
            jx = st.selectbox("Jurisdiction", [j.value for j in Jurisdiction], index=0)
        submitted = st.form_submit_button("Generate NDA")
    if submitted:
        with st.spinner("Drafting NDA..."):
            result = cap_nda.run(
                NDAInput(
                    nda_type=NDAType(nda_type),
                    disclosing_party=disclosing,
                    receiving_party=receiving,
                    purpose=purpose,
                    duration_years=int(duration_years),
                    jurisdiction=Jurisdiction(jx),
                ),
                llm=_llm_client(),
            )
        _show_result(result)
        if result.rendered_markdown:
            st.download_button(
                "Download NDA.md", result.rendered_markdown, file_name="NDA.md"
            )
        _track_cost(result)


def panel_demand() -> None:
    st.header("Letter of demand")
    with st.form("demand"):
        col1, col2 = st.columns(2)
        with col1:
            sender = st.text_input("Sender name", "Acme Pte. Ltd.")
            sender_address = st.text_input(
                "Sender address", "1 Test Way, Singapore 049145"
            )
            sender_contact = st.text_input("Sender contact", "claims@acme.example")
            recipient = st.text_input("Recipient name", "Beta Co. Pte. Ltd.")
            recipient_address = st.text_input(
                "Recipient address", "2 Demo Road, Singapore 048621"
            )
        with col2:
            amount = st.number_input("Amount owed", min_value=0.0, value=12500.0)
            currency = st.selectbox("Currency", ["SGD", "USD", "GBP"], index=0)
            deadline = st.date_input("Deadline", value=date.today())
            prejudice = st.selectbox(
                "Prejudice basis", [p.value for p in PrejudiceBasis], index=0
            )
            jx = st.selectbox("Jurisdiction", [j.value for j in Jurisdiction], index=0)
        description = st.text_input(
            "Description of obligation",
            "Outstanding invoice INV-2026-001 dated 1 March 2026 for consulting services rendered.",
        )
        facts = st.text_area("Facts (optional)", height=120)
        submitted = st.form_submit_button("Draft demand letter")
    if submitted:
        with st.spinner("Drafting demand letter..."):
            result = cap_demand.run(
                DemandLetterInput(
                    sender_name=sender,
                    sender_address=sender_address,
                    sender_contact=sender_contact,
                    recipient_name=recipient,
                    recipient_address=recipient_address,
                    description_of_obligation=description,
                    amount_owed=float(amount),
                    currency=currency,
                    deadline=deadline,
                    prejudice_basis=PrejudiceBasis(prejudice),
                    jurisdiction=Jurisdiction(jx),
                    facts=facts or None,
                ),
                llm=_llm_client(),
            )
        _show_result(result)
        if result.rendered_markdown:
            st.download_button(
                "Download demand_letter.md",
                result.rendered_markdown,
                file_name="demand_letter.md",
            )
        _track_cost(result)


def panel_doc_summary() -> None:
    st.header("Document summary")
    upload = st.file_uploader(
        "Upload a PDF, DOCX, or .md/.txt", type=["pdf", "docx", "md", "txt"]
    )
    pasted = st.text_area("…or paste raw text", height=200)
    if st.button("Summarise") and (upload or pasted):
        if upload is not None:
            data = upload.read()
            if upload.name.lower().endswith(".pdf"):
                text = cap_doc_summary.extract_text_from_pdf(data)
            elif upload.name.lower().endswith(".docx"):
                text = cap_doc_summary.extract_text_from_docx(data)
            else:
                text = data.decode("utf-8", errors="replace")
            filename = upload.name
        else:
            text = pasted
            filename = "pasted.txt"
        with st.spinner("Summarising..."):
            result = cap_doc_summary.run(
                DocumentSummaryInput(document_text=text, filename=filename),
                llm=_llm_client(),
            )
        _show_result(result)
        _track_cost(result)


def panel_deadline() -> None:
    st.header("Deadline / limitation calculator")
    st.caption(
        "Date math is done in pure Python, not by the LLM. The LLM only writes the explanation."
    )
    with st.form("deadline"):
        cause = st.selectbox(
            "Cause of action",
            [
                "contract",
                "tort",
                "personal_injury",
                "latent_damage_negligence",
                "recovery_of_land",
                "judgment_debt",
                "defamation",
                "contract_under_seal",
                "statutory_penalty",
                "equitable_relief",
            ],
        )
        jx = st.selectbox("Jurisdiction", [j.value for j in Jurisdiction], index=0)
        trigger = st.date_input(
            "Trigger date (cause of action accrued)", value=date.today()
        )
        no_llm = st.checkbox("Skip LLM (deterministic-only)", value=False)
        submitted = st.form_submit_button("Compute")
    if submitted:
        result = cap_deadline.run(
            DeadlineInput(
                cause_of_action=cause,
                jurisdiction=Jurisdiction(jx),
                trigger_date=trigger,
            ),
            llm=None if no_llm else _llm_client(),
            use_llm_notes=not no_llm,
        )
        _show_result(result)
        ics = result.output.get("ics_calendar")
        if ics:
            st.download_button(
                "Download diary (.ics)",
                ics,
                file_name="limitation.ics",
                mime="text/calendar",
            )
        _track_cost(result)


def panel_time() -> None:
    st.header("Billable time narrative")
    default = (
        "- duration_hours: 0.4\n  raw_description: call w/ client re. NDA edits\n  matter_reference: ACME-001\n"
        "- duration_hours: 1.2\n  raw_description: drafted letter of demand for unpaid invoice\n  matter_reference: BETA-014\n"
    )
    yaml_text = st.text_area("YAML entries", value=default, height=200)
    if st.button("Narrate"):
        import yaml as _yaml

        rows = _yaml.safe_load(yaml_text) or []
        entries = [TimeEntry(**r) for r in rows]
        with st.spinner("Drafting narratives..."):
            result = cap_time.run(
                TimeNarrativeInput(entries=entries),
                llm=_llm_client(),
            )
        _show_result(result)
        _track_cost(result)


def panel_conflict() -> None:
    st.header("Conflict check")
    st.caption(
        "Rule-based matching runs first. The LLM only explains the recommendation."
    )
    default_existing = json.dumps(
        [
            {
                "matter_id": "M-001",
                "client": "BigCo Holdings Pte Ltd",
                "parties": ["BigCo Holdings Pte Ltd", "Smaller Co Ltd"],
                "description": "M&A advisory",
                "closed": False,
            },
            {
                "matter_id": "M-002",
                "client": "Acme Corp",
                "parties": ["Acme Corp", "Other LLC"],
                "description": "Employment dispute",
                "closed": True,
            },
        ],
        indent=2,
    )
    existing = st.text_area(
        "Existing matters (JSON)", value=default_existing, height=200
    )
    new_parties = st.text_input(
        "New matter parties (comma separated)", "BigCo Pte Ltd, ZZZ Inc"
    )
    related = st.text_input("Related entities", "BigCo Group")
    description = st.text_input("Description", "Commercial litigation")
    if st.button("Run conflict check"):
        rows = json.loads(existing)
        inp = ConflictCheckInput(
            existing=[ExistingMatter(**r) for r in rows],
            new_matter=NewMatter(
                parties=[p.strip() for p in new_parties.split(",") if p.strip()],
                related_entities=[r.strip() for r in related.split(",") if r.strip()],
                description=description,
            ),
        )
        result = cap_conflict.run(inp, llm=_llm_client())
        _show_result(result)
        _track_cost(result)


def panel_about() -> None:
    st.header("About / sources")
    st.markdown(
        "This MVP is **fully self-contained**. The legal knowledge it cites is bundled "
        "in the repo (statutes, clauses, templates), and the agent retrieves grounded "
        "snippets at every step. The LLM is used as a reasoning engine, not as a "
        "source of legal facts."
    )
    st.subheader("Knowledge base contents")
    grouped = get_retriever().grouped_by("category")
    for category, items in grouped.items():
        st.markdown(f"### {category} ({len(items)})")
        st.dataframe(
            [
                {
                    "file": item.source_path,
                    "title": item.title,
                    "jurisdiction": item.metadata.get("jurisdiction", ""),
                }
                for item in sorted(items, key=lambda s: s.source_path)
            ],
            use_container_width=True,
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# Cost tracking footer
# ---------------------------------------------------------------------------


def _track_cost(result) -> None:
    # We don't have per-run usage in CapabilityResult, but we approximate token
    # spend from rendered output size for the UI footer.
    usage = st.session_state.setdefault(
        "cumulative_usage_in", 0
    ), st.session_state.setdefault("cumulative_usage_out", 0)
    # Each capability creates its own LLMClient via _llm_client() so we cannot get
    # cross-call cumulative tokens from a single client. Approximate from the
    # rendered_markdown / output sizes: roughly 1 token per 4 chars.
    text_blob = (result.rendered_markdown or "") + json.dumps(result.output)
    approx_out = len(text_blob) // 4
    approx_in = max(approx_out * 2, 256)  # crude heuristic
    st.session_state["cumulative_usage_in"] = usage[0] + approx_in
    st.session_state["cumulative_usage_out"] = usage[1] + approx_out


def _footer() -> None:
    use_local = st.session_state.get("use_local", False)
    s = load_settings(local_override=use_local)
    in_t = st.session_state.get("cumulative_usage_in", 0)
    out_t = st.session_state.get("cumulative_usage_out", 0)
    cost = estimate_cost_usd(
        s.provider,
        s.model,
        type("U", (), {"input_tokens": in_t, "output_tokens": out_t})(),
    )
    st.divider()
    st.caption(
        f"Approximate token spend this session: ~{in_t:,} in / ~{out_t:,} out · "
        f"~${cost:.3f} (rough estimate; local models cost $0)."
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def panel_smart_routing() -> None:
    from ..router import route

    st.header("Smart routing (ask)")
    st.write(
        "Type a single natural-language request. The router picks the best "
        "capability via regex rules first; if none match it asks the LLM "
        "(< 100-token classifier prompt)."
    )
    text = st.text_area(
        "Request",
        value="draft an NDA between Acme Pte Ltd and Beta LLP, mutual, 2 years",
        height=120,
    )
    if not st.button("Route + run"):
        return
    decision = route(text, llm=_llm_client())
    st.info(
        f"**Routed to**: `{decision.capability}` · via `{decision.via}` · "
        f"confidence {decision.confidence:.2f}\n\n"
        f"matched pattern: `{decision.matched_pattern or '-'}`"
    )

    if decision.capability == "intake":
        result = cap_intake.run(
            IntakeInput(free_text=text, jurisdiction=Jurisdiction.SG),
            llm=_llm_client(),
        )
        _show_result(result)
        _track_cost(result)
    elif decision.capability == "nda":
        from ..cli import _parse_nda_freeform  # reuse the same parser

        result = cap_nda.run(_parse_nda_freeform(text), llm=_llm_client())
        _show_result(result)
        _track_cost(result)
    elif decision.capability == "deadline_calc":
        from ..cli import _parse_deadline_freeform

        result = cap_deadline.run(_parse_deadline_freeform(text), llm=_llm_client())
        _show_result(result)
        _track_cost(result)
    else:
        st.warning(
            f"`{decision.capability}` requires structured input. "
            "Use the per-capability panel instead."
        )


def main() -> None:
    _setup_page()
    capability, use_local, smart_routing = _sidebar()
    st.session_state["use_local"] = use_local
    st.title("Lawyer Admin AI Agent")
    _banner()

    if smart_routing:
        panel_smart_routing()
    elif capability == "Client intake":
        panel_intake()
    elif capability == "NDA generator":
        panel_nda()
    elif capability == "Letter of demand":
        panel_demand()
    elif capability == "Document summary":
        panel_doc_summary()
    elif capability == "Deadline calculator":
        panel_deadline()
    elif capability == "Billable time narrative":
        panel_time()
    elif capability == "Conflict check":
        panel_conflict()
    elif capability == "About / sources":
        panel_about()
    _footer()


if __name__ == "__main__":  # pragma: no cover
    main()
