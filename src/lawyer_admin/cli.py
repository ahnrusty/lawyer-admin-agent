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
    console.print(
        f"provider={s.provider}\nmodel={s.model}\nollama={s.ollama_base_url}\n"
        f"chroma_dir={s.chroma_persist_dir}\nembedding_model={s.embedding_model_name}"
    )


if __name__ == "__main__":  # pragma: no cover
    app()
