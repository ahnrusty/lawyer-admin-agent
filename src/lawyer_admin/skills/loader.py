"""Rules and skills loader + prompt assembler.

Discovery order for `rules/` and `skills/` (first hit wins):
1. Workspace root, walking up from this file.
2. Sibling of the package directory.
3. `LAWYER_ADMIN_RULES_DIR` / `LAWYER_ADMIN_SKILLS_DIR` env overrides.

Public API:
- `load_rules() -> str`  — concatenated, ordered rules block.
- `load_skill(name) -> Skill` — skill body + frontmatter.
- `assemble_prompt(skill, structured_input, retrieved_context, output_schema_hint) -> AssembledPrompt`
- `estimate_tokens(text) -> int` — rough heuristic, ~4 chars per token.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import frontmatter  # type: ignore[import-untyped]

PKG_DIR = Path(__file__).resolve().parent.parent  # src/lawyer_admin
SRC_DIR = PKG_DIR.parent  # src/
WORKSPACE_DIR = SRC_DIR.parent  # repo root


def _resolve_dir(env_var: str, name: str) -> Path:
    """Find a `rules/` or `skills/` directory.

    Search order:
      1. ENV override (`LAWYER_ADMIN_RULES_DIR` / `LAWYER_ADMIN_SKILLS_DIR`).
      2. Workspace root (preferred for editable runs).
      3. Walk up from PKG_DIR until found.
    """
    override = os.getenv(env_var)
    if override and Path(override).is_dir():
        return Path(override)
    candidates = [WORKSPACE_DIR / name, PKG_DIR / name, SRC_DIR / name]
    for c in candidates:
        if c.is_dir():
            return c
    # Last-ditch walk upwards from PKG_DIR.
    cur = PKG_DIR
    for _ in range(6):
        cand = cur / name
        if cand.is_dir():
            return cand
        cur = cur.parent
    raise FileNotFoundError(
        f"Could not locate `{name}/` directory. Set ${env_var} or place it at the repo root."
    )


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    when_to_use: str
    inputs: list[str]
    outputs: list[str]
    examples_dir: str
    body: str
    budget_tokens: int = 2000
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AssembledPrompt:
    """The result of prompt composition.

    `system` is sent as the system prompt. `user` is the user-turn prompt.
    """

    system: str
    user: str
    estimated_tokens: int
    skill_name: str

    @property
    def total_text(self) -> str:
        return self.system + "\n\n" + self.user


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def load_rules() -> str:
    """Return the concatenated rules block."""
    rules_dir = _resolve_dir("LAWYER_ADMIN_RULES_DIR", "rules")
    items: list[tuple[int, str, str]] = []
    for path in sorted(rules_dir.glob("*.md")):
        post = frontmatter.loads(path.read_text(encoding="utf-8"))
        order = int(post.metadata.get("order", 100))
        rid = str(post.metadata.get("id", path.stem))
        items.append((order, rid, post.content.strip()))
    items.sort(key=lambda t: (t[0], t[1]))
    blocks: list[str] = ["# RULES (always apply)"]
    for _, rid, body in items:
        blocks.append(f"## {rid}\n\n{body}")
    return "\n\n".join(blocks).strip()


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------


def _parse_skill(name: str, raw: str) -> Skill:
    post = frontmatter.loads(raw)
    md = post.metadata
    return Skill(
        name=str(md.get("name", name)),
        description=str(md.get("description", "")),
        when_to_use=str(md.get("when_to_use", "")),
        inputs=(
            list(md.get("inputs", []) or [])
            if isinstance(md.get("inputs"), list)
            else _split_csv(md.get("inputs"))
        ),
        outputs=(
            list(md.get("outputs", []) or [])
            if isinstance(md.get("outputs"), list)
            else _split_csv(md.get("outputs"))
        ),
        examples_dir=str(md.get("examples_dir", "")),
        body=post.content.strip(),
        budget_tokens=int(md.get("budget_tokens", 2000)),
        metadata=dict(md),
    )


def _split_csv(v: Any) -> list[str]:
    if not v:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v]
    return [s.strip() for s in str(v).split(",") if s.strip()]


@lru_cache(maxsize=16)
def load_skill(name: str) -> Skill:
    """Load the SKILL.md for the given capability name.

    Looks in `skills/<name>/SKILL.md` and accepts either underscore or
    hyphen variants (`demand_letter` <-> `demand-letter`).
    """
    skills_dir = _resolve_dir("LAWYER_ADMIN_SKILLS_DIR", "skills")
    candidates = [
        skills_dir / name / "SKILL.md",
        skills_dir / name.replace("_", "-") / "SKILL.md",
        skills_dir / name.replace("-", "_") / "SKILL.md",
    ]
    for path in candidates:
        if path.is_file():
            return _parse_skill(name, path.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"SKILL.md not found for capability: {name}")


def list_skills() -> list[Skill]:
    skills_dir = _resolve_dir("LAWYER_ADMIN_SKILLS_DIR", "skills")
    out: list[Skill] = []
    for child in sorted(skills_dir.iterdir()):
        skill_md = child / "SKILL.md"
        if skill_md.is_file():
            out.append(_parse_skill(child.name, skill_md.read_text(encoding="utf-8")))
    return out


# ---------------------------------------------------------------------------
# Prompt assembly
# ---------------------------------------------------------------------------


def estimate_tokens(text: str) -> int:
    """Roughly 4 characters per token. Cheap and adequate for budgeting."""
    return max(1, len(text) // 4)


def assemble_prompt(
    skill: Skill | str,
    structured_input: dict[str, Any],
    retrieved_context: str = "",
    output_schema_hint: str | None = None,
) -> AssembledPrompt:
    """Compose `RULES + SKILL + RETRIEVED + INPUT_JSON + OUTPUT_SCHEMA`.

    `system` prompt = RULES + SKILL (these are stable, can be cached by some
    providers).
    `user` prompt = RETRIEVED + INPUT_JSON + OUTPUT_SCHEMA (the per-call data).
    """
    skill_obj = load_skill(skill) if isinstance(skill, str) else skill

    rules = load_rules()
    system = (
        rules + "\n\n# SKILL: " + skill_obj.name + "\n\n" + skill_obj.body
    ).strip()

    user_blocks: list[str] = []
    if retrieved_context:
        user_blocks.append("# RETRIEVED CONTEXT\n\n" + retrieved_context.strip())
    user_blocks.append(
        "# STRUCTURED INPUT\n\n```json\n"
        + json.dumps(structured_input, indent=2, default=_json_default)
        + "\n```"
    )
    if output_schema_hint:
        user_blocks.append(
            "# OUTPUT SCHEMA\n\n```json\n" + output_schema_hint.strip() + "\n```"
        )
    user = "\n\n".join(user_blocks)

    total = estimate_tokens(system) + estimate_tokens(user)
    return AssembledPrompt(
        system=system,
        user=user,
        estimated_tokens=total,
        skill_name=skill_obj.name,
    )


def _json_default(obj: Any) -> Any:
    """JSON serialiser for things like dates / Pydantic enums."""
    try:
        from datetime import date, datetime  # local import for clarity

        if isinstance(obj, (date, datetime)):
            return obj.isoformat()
    except Exception:
        pass
    if hasattr(obj, "value"):  # enums
        return obj.value
    return str(obj)
