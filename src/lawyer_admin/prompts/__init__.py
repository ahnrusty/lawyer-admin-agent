"""Prompt loader. Reads sibling .md / .txt files in this directory."""

from __future__ import annotations

from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent


def load_prompt(name: str) -> str:
    for ext in (".md", ".txt"):
        p = PROMPTS_DIR / f"{name}{ext}"
        if p.exists():
            return p.read_text(encoding="utf-8").strip()
    raise FileNotFoundError(f"Prompt not found: {name}")
