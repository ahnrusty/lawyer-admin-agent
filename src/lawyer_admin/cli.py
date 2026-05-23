"""Typer-based CLI."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Annotated

import typer
import yaml
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from .capabilities import (
    conflict_check as cap_conflict,
)
from .capabilities import (
    deadline_calc as cap_deadline,
)
from .capabilities import (
    demand_letter as cap_demand,
)
from .capabilities import (
    doc_summary as cap_doc_summary,
)
from .capabilities import (
    intake as cap_intake,
)
from .capabilities import (
    nda as cap_nda,
)
from .capabilities import (
    time_narrative as cap_time,
)
from .config import load_settings
from .llm import LLMClient
from .models import (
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

app = typer.Typer(
    name="lawyer-admin",
    add_completion=False,
    help="Working MVP of an AI agent for routine legal admin tasks.",
)
console = Console()


def _llm(local: bool) -> LLMClient:
    s = load_settings(local_override=local)
    console.print(
        Panel(
            f"provider=[bold]{s.provider}[/bold]  model=[bold]{s.model}[/bold]",
            title="LLM",
            border_style="blue",
            expand=False,
        )
    )
    return LLMClient(s)


def _print_result(result, *, show_markdown: bool = True) -> None:
    if show_markdown and result.rendered_markdown:
        console.print(Markdown(result.rendered_markdown))
        console.rule()
    if result.grounding:
        t = Table("source", "title", "score", title="Grounded sources")
        for g in result.grounding:
            t.add_row(
                g.source_path, g.title, f"{g.score:.3f}" if g.score is not None else ""
            )
        console.print(t)
    if result.validation_issues:
        t2 = Table("severity", "code", "message", title="Validation")
        for issue in result.validation_issues:
            colour = {"error": "red", "warning": "yellow"}.get(issue.severity, "white")
            t2.add_row(f"[{colour}]{issue.severity}[/]", issue.code, issue.message)
        console.print(t2)
    console.print(
        f"[dim]capability={result.capability} retried_once={result.retried_once}[/]"
    )


# ----- intake ---------------------------------------------------------------


@app.command()
def intake(
    text: Annotated[
        str, typer.Argument(help="Free-text description from the prospect")
    ],
    jurisdiction: Annotated[
        Jurisdiction, typer.Option("--jurisdiction", "-j")
    ] = Jurisdiction.SG,
    local: Annotated[
        bool, typer.Option("--local", help="Force Ollama local backend")
    ] = False,
) -> None:
    """Convert free-text prospect description into a structured matter file."""
    inp = IntakeInput(free_text=text, jurisdiction=jurisdiction)
    res = cap_intake.run(inp, llm=_llm(local))
    _print_result(res, show_markdown=False)
    console.print(Panel(json.dumps(res.output, indent=2), title="IntakeOutput JSON"))


# ----- nda ------------------------------------------------------------------


@app.command()
def nda(
    disclosing: Annotated[str, typer.Option("--disclosing")],
    receiving: Annotated[str, typer.Option("--receiving")],
    purpose: Annotated[str, typer.Option("--purpose")],
    nda_type: Annotated[NDAType, typer.Option("--type")] = NDAType.MUTUAL,
    duration_years: Annotated[int, typer.Option("--years")] = 3,
    jurisdiction: Annotated[
        Jurisdiction, typer.Option("--jurisdiction", "-j")
    ] = Jurisdiction.SG,
    out: Annotated[
        Path | None, typer.Option("--out", help="Write Markdown to this file")
    ] = None,
    local: Annotated[bool, typer.Option("--local")] = False,
) -> None:
    """Generate an NDA Markdown document."""
    inp = NDAInput(
        nda_type=nda_type,
        disclosing_party=disclosing,
        receiving_party=receiving,
        purpose=purpose,
        duration_years=duration_years,
        jurisdiction=jurisdiction,
    )
    res = cap_nda.run(inp, llm=_llm(local))
    _print_result(res)
    if out:
        out.write_text(res.rendered_markdown or "", encoding="utf-8")
        console.print(f"[green]Wrote {out}[/]")


# ----- demand letter --------------------------------------------------------


@app.command("demand-letter")
def demand_letter(
    sender: Annotated[str, typer.Option("--sender")],
    sender_address: Annotated[str, typer.Option("--sender-address")],
    sender_contact: Annotated[str, typer.Option("--sender-contact")],
    recipient: Annotated[str, typer.Option("--recipient")],
    recipient_address: Annotated[str, typer.Option("--recipient-address")],
    description: Annotated[str, typer.Option("--description")],
    amount: Annotated[float, typer.Option("--amount")],
    deadline: Annotated[str, typer.Option("--deadline", help="ISO YYYY-MM-DD")],
    currency: Annotated[str, typer.Option("--currency")] = "SGD",
    prejudice: Annotated[
        PrejudiceBasis, typer.Option("--prejudice")
    ] = PrejudiceBasis.UNMARKED,
    jurisdiction: Annotated[
        Jurisdiction, typer.Option("--jurisdiction", "-j")
    ] = Jurisdiction.SG,
    facts: Annotated[str | None, typer.Option("--facts")] = None,
    out: Annotated[Path | None, typer.Option("--out")] = None,
    local: Annotated[bool, typer.Option("--local")] = False,
) -> None:
    """Draft a Letter of Demand."""
    inp = DemandLetterInput(
        sender_name=sender,
        sender_address=sender_address,
        sender_contact=sender_contact,
        recipient_name=recipient,
        recipient_address=recipient_address,
        description_of_obligation=description,
        amount_owed=amount,
        currency=currency,
        deadline=date.fromisoformat(deadline),
        prejudice_basis=prejudice,
        jurisdiction=jurisdiction,
        facts=facts,
    )
    res = cap_demand.run(inp, llm=_llm(local))
    _print_result(res)
    if out:
        out.write_text(res.rendered_markdown or "", encoding="utf-8")
        console.print(f"[green]Wrote {out}[/]")


# ----- doc summary ----------------------------------------------------------


@app.command("doc-summary")
def doc_summary(
    path: Annotated[Path, typer.Argument(help="Path to PDF, DOCX, or text file")],
    local: Annotated[bool, typer.Option("--local")] = False,
) -> None:
    """Summarise a contract or other legal document."""
    text = cap_doc_summary.extract_text_from_path(path)
    inp = DocumentSummaryInput(document_text=text, filename=path.name)
    res = cap_doc_summary.run(inp, llm=_llm(local))
    _print_result(res)


# ----- deadline calc --------------------------------------------------------


@app.command("deadline")
def deadline(
    cause: Annotated[
        str, typer.Option("--cause", help="e.g. contract, tort, personal_injury")
    ],
    trigger: Annotated[str, typer.Option("--trigger", help="ISO YYYY-MM-DD")],
    jurisdiction: Annotated[
        Jurisdiction, typer.Option("--jurisdiction", "-j")
    ] = Jurisdiction.SG,
    ics_out: Annotated[
        Path | None, typer.Option("--ics", help="Write .ics calendar here")
    ] = None,
    local: Annotated[bool, typer.Option("--local")] = False,
    no_llm: Annotated[
        bool, typer.Option("--no-llm", help="Skip LLM-generated explanation")
    ] = False,
) -> None:
    """Compute a limitation date and review milestones (deterministic)."""
    inp = DeadlineInput(
        cause_of_action=cause,
        jurisdiction=jurisdiction,
        trigger_date=date.fromisoformat(trigger),
    )
    llm = None if no_llm else _llm(local)
    res = cap_deadline.run(inp, llm=llm, use_llm_notes=not no_llm)
    _print_result(res)
    if ics_out and res.output.get("ics_calendar"):
        ics_out.write_text(res.output["ics_calendar"], encoding="utf-8")
        console.print(f"[green]Wrote {ics_out}[/]")


# ----- time narrative -------------------------------------------------------


@app.command("time-narrative")
def time_narrative(
    yaml_file: Annotated[
        Path,
        typer.Argument(
            help="YAML list of {duration_hours, raw_description, matter_reference}"
        ),
    ],
    voice: Annotated[str, typer.Option("--voice")] = "formal",
    local: Annotated[bool, typer.Option("--local")] = False,
) -> None:
    """Convert terse time entries into client-ready narratives."""
    raw = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
    entries = [TimeEntry(**e) for e in raw]
    inp = TimeNarrativeInput(entries=entries, voice=voice)
    res = cap_time.run(inp, llm=_llm(local))
    _print_result(res)


# ----- conflict check -------------------------------------------------------


@app.command("conflict-check")
def conflict_check(
    existing: Annotated[
        Path, typer.Option("--existing", help="JSON or YAML list of existing matters")
    ],
    new_parties: Annotated[
        str, typer.Option("--new-parties", help="comma-separated party names")
    ],
    related: Annotated[
        str, typer.Option("--related", help="comma-separated related entity names")
    ] = "",
    description: Annotated[str | None, typer.Option("--description")] = None,
    local: Annotated[bool, typer.Option("--local")] = False,
) -> None:
    """Run rule-based conflict matching, with an LLM-generated explanation."""
    text = existing.read_text(encoding="utf-8")
    if existing.suffix.lower() in {".yaml", ".yml"}:
        rows = yaml.safe_load(text)
    else:
        rows = json.loads(text)
    existing_objs = [ExistingMatter(**r) for r in rows]
    new_obj = NewMatter(
        parties=[p.strip() for p in new_parties.split(",") if p.strip()],
        related_entities=[r.strip() for r in related.split(",") if r.strip()],
        description=description,
    )
    inp = ConflictCheckInput(existing=existing_objs, new_matter=new_obj)
    llm = _llm(local) if existing_objs else None
    res = cap_conflict.run(inp, llm=llm)
    _print_result(res)


# ----- info ----------------------------------------------------------------


@app.command()
def info() -> None:
    """Show settings and resolved provider."""
    s = load_settings()
    from .models import get_profile

    profile = get_profile(s.model)
    console.print(
        f"provider={s.provider}\nmodel={s.model}\nollama={s.ollama_base_url}\n"
        f"chroma_dir={s.chroma_persist_dir}\nembedding_model={s.embedding_model_name}"
    )
    console.print(
        f"profile.recommended_capabilities={profile.recommended_capabilities}\n"
        f"profile.notes={profile.notes}"
    )


@app.command()
def ask(
    text: Annotated[str, typer.Argument(help="Free-text request")],
    local: Annotated[bool, typer.Option("--local")] = False,
    show_tokens: Annotated[bool, typer.Option("--show-tokens")] = False,
) -> None:
    """Smart routing: pick a capability from free-text input and run it.

    Examples:
        lawyer-admin ask "draft an NDA between Acme Pte Ltd and Beta LLP, mutual, 2 years"
        lawyer-admin ask "compute the SG limitation date for a contract claim from 2024-03-15"
    """
    from .router import route

    decision = route(text, llm=_llm(local) if not _is_rules_only(text) else None)
    console.print(
        Panel(
            f"capability=[bold]{decision.capability}[/]  via=[cyan]{decision.via}[/]  "
            f"confidence={decision.confidence:.2f}\nmatched={decision.matched_pattern or '-'}",
            title="Router",
            border_style="cyan",
            expand=False,
        )
    )
    cap = decision.capability
    llm = _llm(local)
    if cap == "intake":
        res = cap_intake.run(
            IntakeInput(free_text=text, jurisdiction=Jurisdiction.SG), llm=llm
        )
        _print_result(res, show_markdown=False)
        console.print(
            Panel(json.dumps(res.output, indent=2), title="IntakeOutput JSON")
        )
    elif cap == "nda":
        parsed = _parse_nda_freeform(text)
        res = cap_nda.run(parsed, llm=llm)
        _print_result(res)
    elif cap == "demand_letter":
        console.print(
            "[yellow]Letter of demand needs structured fields. Use the 'demand-letter' subcommand or the UI.[/]"
        )
    elif cap == "deadline_calc":
        parsed = _parse_deadline_freeform(text)
        res = cap_deadline.run(parsed, llm=llm)
        _print_result(res)
    elif cap == "time_narrative":
        console.print(
            "[yellow]Time-narrative needs structured entries. Use the 'time-narrative' subcommand.[/]"
        )
        return
    elif cap == "conflict_check":
        console.print(
            "[yellow]Conflict-check needs an existing matters list. Use the 'conflict-check' subcommand.[/]"
        )
        return
    elif cap == "doc_summary":
        console.print(
            "[yellow]Doc-summary needs an uploaded document. Use the 'doc-summary' subcommand.[/]"
        )
        return
    if show_tokens:
        _show_tokens(llm)


def _is_rules_only(text: str) -> bool:
    """If a regex rule fires, we don't need an LLM call to route."""
    from .router import route_by_rules

    return route_by_rules(text) is not None


def _show_tokens(llm: LLMClient) -> None:
    u = llm.cumulative_usage
    console.print(
        f"[dim]tokens (cumulative this CLI run): in={u.input_tokens} out={u.output_tokens} total={u.total}[/]"
    )


_NDA_PARTIES_RE = __import__("re").compile(
    r"between\s+(?P<a>[A-Z][A-Za-z0-9 .,&'()-]+?)\s+and\s+(?P<b>[A-Z][A-Za-z0-9 .,&'()-]+?)(?:[,.]|$|\s+for\b|\s+regarding\b|\s+mutual\b|\s+one[-\s]way\b|\s+\d)",
    __import__("re").IGNORECASE,
)
_NDA_YEARS_RE = __import__("re").compile(
    r"(\d+)\s*(?:year|yr)s?", __import__("re").IGNORECASE
)
_NDA_TYPE_RE = __import__("re").compile(
    r"\b(mutual|one[-\s]way|unilateral)\b", __import__("re").IGNORECASE
)
_NDA_PURPOSE_RE = __import__("re").compile(
    r"(?:for|regarding|re:)\s+(?P<purpose>[^.,]+?)(?:\.|,|$)",
    __import__("re").IGNORECASE,
)


def _parse_nda_freeform(text: str) -> NDAInput:
    """Best-effort extraction. Falls back to placeholders for missing fields."""
    parties = _NDA_PARTIES_RE.search(text)
    a = parties.group("a").strip() if parties else "{{disclosing_party}}"
    b = parties.group("b").strip() if parties else "{{receiving_party}}"
    yrs_m = _NDA_YEARS_RE.search(text)
    duration = int(yrs_m.group(1)) if yrs_m else 3
    type_m = _NDA_TYPE_RE.search(text)
    nda_t = (
        NDAType.ONE_WAY
        if (type_m and "one" in type_m.group(1).lower())
        else NDAType.MUTUAL
    )
    if type_m and "unilateral" in type_m.group(1).lower():
        nda_t = NDAType.ONE_WAY
    purp_m = _NDA_PURPOSE_RE.search(text)
    purpose = (
        purp_m.group("purpose").strip()
        if purp_m
        else "Discussion of a potential commercial arrangement"
    )
    return NDAInput(
        nda_type=nda_t,
        disclosing_party=a,
        receiving_party=b,
        purpose=purpose,
        duration_years=duration,
        jurisdiction=Jurisdiction.SG,
    )


_DEAD_DATE_RE = __import__("re").compile(r"(\d{4}-\d{2}-\d{2})")
_DEAD_CAUSE_RE = __import__("re").compile(
    r"\b(contract|tort|personal[-\s]injury|defamation|recovery[-\s]of[-\s]land|judgment[-\s]debt|equitable[-\s]relief)\b",
    __import__("re").IGNORECASE,
)


def _parse_deadline_freeform(text: str) -> DeadlineInput:
    cause_m = _DEAD_CAUSE_RE.search(text)
    cause = (
        cause_m.group(1).lower().replace(" ", "_").replace("-", "_")
        if cause_m
        else "contract"
    )
    date_m = _DEAD_DATE_RE.search(text)
    trigger = date.fromisoformat(date_m.group(1)) if date_m else date.today()
    return DeadlineInput(
        cause_of_action=cause,
        jurisdiction=Jurisdiction.SG,
        trigger_date=trigger,
    )


if __name__ == "__main__":  # pragma: no cover
    app()
