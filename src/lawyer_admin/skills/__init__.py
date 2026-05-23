"""Skills + rules + prompt assembly.

The agent loads a small set of always-on rules and a per-capability skill,
combines them with retrieved context and the user's structured input, and
sends a much smaller prompt to the LLM than a monolithic system prompt
would. Skills + rules live OUTSIDE the package source, in workspace-root
`rules/` and `skills/` directories, so a maintainer can edit them without
shipping a code change.
"""

from .loader import (
    AssembledPrompt,
    Skill,
    assemble_prompt,
    estimate_tokens,
    list_skills,
    load_rules,
    load_skill,
)

__all__ = [
    "AssembledPrompt",
    "Skill",
    "assemble_prompt",
    "estimate_tokens",
    "list_skills",
    "load_rules",
    "load_skill",
]
