"""Benchmark a model across the bundled cases.

Usage:
    python -m benchmarks.run --model qwen3:8b
    python -m benchmarks.run --model gemma3:12b --capability nda
    python -m benchmarks.run --model gpt-4o-mini --output benchmarks/results/gpt-4o-mini.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from lawyer_admin.capabilities import (
    conflict_check as cap_conflict,
)
from lawyer_admin.capabilities import (
    deadline_calc as cap_deadline,
)
from lawyer_admin.capabilities import (
    demand_letter as cap_demand,
)
from lawyer_admin.capabilities import (
    doc_summary as cap_doc_summary,
)
from lawyer_admin.capabilities import (
    intake as cap_intake,
)
from lawyer_admin.capabilities import (
    nda as cap_nda,
)
from lawyer_admin.capabilities import (
    time_narrative as cap_time,
)
from lawyer_admin.config import load_settings
from lawyer_admin.llm import LLMClient
from lawyer_admin.models import (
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
    get_profile,
)

CASES_FILE = Path(__file__).parent / "cases.yaml"


@dataclass
class CaseResult:
    case_id: str
    capability: str
    passed: bool
    duration_ms: int
    must_include_misses: list[str] = field(default_factory=list)
    must_not_include_hits: list[str] = field(default_factory=list)
    error: str | None = None
    output_excerpt: str = ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _load_cases() -> list[dict[str, Any]]:
    return list(yaml.safe_load(CASES_FILE.read_text(encoding="utf-8")).get("cases", []))


def _coerce_date(v: Any) -> date | str:
    if isinstance(v, date):
        return v
    if isinstance(v, str):
        try:
            return date.fromisoformat(v)
        except ValueError:
            return v
    return v


def _build_input(capability: str, raw: dict[str, Any]) -> Any:
    if capability == "intake":
        raw = dict(raw)
        if "intake_date" in raw and isinstance(raw["intake_date"], str):
            raw["intake_date"] = date.fromisoformat(raw["intake_date"])
        return IntakeInput(**raw)
    if capability == "nda":
        return NDAInput(
            nda_type=NDAType(raw.get("nda_type", "mutual")),
            disclosing_party=raw["disclosing_party"],
            receiving_party=raw["receiving_party"],
            purpose=raw["purpose"],
            duration_years=raw.get("duration_years", 3),
            jurisdiction=Jurisdiction(raw.get("jurisdiction", "SG")),
        )
    if capability == "demand_letter":
        return DemandLetterInput(
            sender_name=raw["sender_name"],
            sender_address=raw["sender_address"],
            sender_contact=raw["sender_contact"],
            recipient_name=raw["recipient_name"],
            recipient_address=raw["recipient_address"],
            description_of_obligation=raw["description_of_obligation"],
            amount_owed=float(raw["amount_owed"]),
            currency=raw.get("currency", "SGD"),
            deadline=_coerce_date(raw["deadline"]),
            prejudice_basis=PrejudiceBasis(raw.get("prejudice_basis", "unmarked")),
            jurisdiction=Jurisdiction(raw.get("jurisdiction", "SG")),
        )
    if capability == "doc_summary":
        return DocumentSummaryInput(
            document_text=raw["document_text"], filename=raw.get("filename")
        )
    if capability == "deadline_calc":
        return DeadlineInput(
            cause_of_action=raw["cause_of_action"],
            jurisdiction=Jurisdiction(raw.get("jurisdiction", "SG")),
            trigger_date=_coerce_date(raw["trigger_date"]),
        )
    if capability == "time_narrative":
        return TimeNarrativeInput(
            entries=[TimeEntry(**e) for e in raw["entries"]],
            voice=raw.get("voice", "formal"),
        )
    if capability == "conflict_check":
        return ConflictCheckInput(
            existing=[ExistingMatter(**e) for e in raw["existing"]],
            new_matter=NewMatter(**raw["new_matter"]),
        )
    raise ValueError(f"Unknown capability: {capability}")


def _run_case(case: dict[str, Any], llm: LLMClient) -> CaseResult:
    cap_name = case["capability"]
    inp = _build_input(cap_name, case["input"])
    t0 = time.time()
    try:
        if cap_name == "intake":
            res = cap_intake.run(inp, llm=llm)
        elif cap_name == "nda":
            res = cap_nda.run(inp, llm=llm)
        elif cap_name == "demand_letter":
            res = cap_demand.run(inp, llm=llm)
        elif cap_name == "doc_summary":
            res = cap_doc_summary.run(inp, llm=llm)
        elif cap_name == "deadline_calc":
            # deadline does not need an LLM; pass it for the notes paragraph only
            res = cap_deadline.run(inp, llm=llm, use_llm_notes=True)
        elif cap_name == "time_narrative":
            res = cap_time.run(inp, llm=llm)
        elif cap_name == "conflict_check":
            res = cap_conflict.run(inp, llm=llm)
        else:
            return CaseResult(
                case_id=case["id"],
                capability=cap_name,
                passed=False,
                duration_ms=0,
                error=f"Unknown capability {cap_name}",
            )
    except Exception as exc:  # noqa: BLE001 - benchmark is best-effort
        return CaseResult(
            case_id=case["id"],
            capability=cap_name,
            passed=False,
            duration_ms=int((time.time() - t0) * 1000),
            error=f"{type(exc).__name__}: {exc}",
        )
    elapsed = int((time.time() - t0) * 1000)
    output_blob = (
        (res.rendered_markdown or "") + "\n" + json.dumps(res.output, default=str)
    )
    must_inc = case.get("expected_must_include", []) or []
    must_not = case.get("expected_must_not_include", []) or []
    misses = [p for p in must_inc if not _matches(p, output_blob)]
    hits = [p for p in must_not if _matches(p, output_blob)]
    passed = not misses and not hits
    return CaseResult(
        case_id=case["id"],
        capability=cap_name,
        passed=passed,
        duration_ms=elapsed,
        must_include_misses=misses,
        must_not_include_hits=hits,
        output_excerpt=output_blob[:300].replace("\n", " "),
    )


def _matches(pattern: str, text: str) -> bool:
    """A 'must include' / 'must not include' entry can be plain substring or regex.

    We treat any string starting with `(?` or containing regex metacharacters
    as a regex. Otherwise it's a literal substring.
    """
    if pattern.startswith("(?") or any(c in pattern for c in "|.*+?[](){}\\^$"):
        try:
            return bool(re.search(pattern, text))
        except re.error:
            return pattern in text
    return pattern in text


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Local-model benchmark for lawyer-admin-agent."
    )
    p.add_argument(
        "--model", required=False, help="Override model name (otherwise from env)"
    )
    p.add_argument(
        "--capability", default="all", help="Limit to one capability or 'all'"
    )
    p.add_argument("--output", help="Write JSON results to this path")
    p.add_argument(
        "--limit", type=int, default=None, help="Run only the first N matching cases"
    )
    p.add_argument(
        "--require-ollama", action="store_true", help="Skip if Ollama is not reachable"
    )
    args = p.parse_args(argv)

    if args.model:
        # Force the model via env var so the rest of the codebase picks it up.
        if ":" in args.model:  # ollama-style
            os.environ["LLM_PROVIDER"] = "ollama"
            os.environ["OLLAMA_MODEL"] = args.model
        elif "claude" in args.model:
            os.environ["LLM_PROVIDER"] = "anthropic"
            os.environ["ANTHROPIC_MODEL"] = args.model
        elif args.model.startswith("gpt"):
            os.environ["LLM_PROVIDER"] = "openai"
            os.environ["OPENAI_MODEL"] = args.model
        # Bust caches that read settings at import time.
        from lawyer_admin import config

        config.load_dotenv()

    settings = load_settings()
    profile = get_profile(settings.model)

    if args.require_ollama and settings.provider == "ollama":
        import httpx

        try:
            r = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=2.0)
            r.raise_for_status()
        except Exception as exc:
            print(f"Ollama not reachable at {settings.ollama_base_url}: {exc}")
            return 2

    llm = LLMClient(settings)
    cases = _load_cases()
    if args.capability != "all":
        cases = [c for c in cases if c["capability"] == args.capability]
    if args.limit:
        cases = cases[: args.limit]
    print(f"Running {len(cases)} cases against {settings.provider}:{settings.model}")

    results: list[CaseResult] = []
    for case in cases:
        sys.stdout.write(f"  - {case['id']:<36} ")
        sys.stdout.flush()
        r = _run_case(case, llm)
        results.append(r)
        marker = "PASS" if r.passed else "FAIL"
        print(f"{marker} ({r.duration_ms} ms)")

    by_cap: dict[str, list[CaseResult]] = {}
    for r in results:
        by_cap.setdefault(r.capability, []).append(r)

    print("\n=== Per-capability summary ===")
    print(f"{'Capability':<22} {'Pass':>5} {'Total':>6} {'Rate':>7}")
    for cap, rs in sorted(by_cap.items()):
        passed = sum(1 for r in rs if r.passed)
        total = len(rs)
        rate = passed / total if total else 0.0
        print(f"{cap:<22} {passed:>5} {total:>6} {rate*100:>6.1f}%")

    overall_passed = sum(1 for r in results if r.passed)
    overall_rate = overall_passed / len(results) if results else 0.0
    print(f"\nOverall: {overall_passed}/{len(results)} ({overall_rate*100:.1f}%)")

    payload = {
        "model": settings.model,
        "provider": settings.provider,
        "profile_recommended": profile.recommended_capabilities,
        "overall_pass_rate": overall_rate,
        "by_capability": {
            cap: {
                "passed": sum(1 for r in rs if r.passed),
                "total": len(rs),
                "pass_rate": sum(1 for r in rs if r.passed) / len(rs) if rs else 0.0,
                "recommended": (
                    (sum(1 for r in rs if r.passed) / len(rs)) >= 0.8 if rs else False
                ),
            }
            for cap, rs in by_cap.items()
        },
        "results": [asdict(r) for r in results],
    }

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"\nWrote: {out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
