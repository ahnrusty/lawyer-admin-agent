#!/usr/bin/env python3
"""Refresh bundled statute snippets from public sources.

This is an OFFLINE developer utility. It is NOT called at runtime. The bundled
knowledge base is the source of truth for the running app.

Usage:
    python scripts/refresh_knowledge.py [--source NAME]

Sources are looked up in `scripts/refresh_knowledge_sources.yaml`. By default
the script:
- Fetches each statute URL via httpx.
- Writes the raw HTML/text under `knowledge/.refresh-cache/<source-id>.raw`.
- Does NOT overwrite the curated `.md` files. The maintainer is expected to
  manually diff the new raw against the curated file and update by hand.

Reason: the curated `.md` files include human-edited summaries, jurisdiction
warnings, and frontmatter that an automated overwrite would clobber.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCES_FILE = (
    Path(__file__).resolve().parent / "refresh_knowledge_sources.yaml"
)
CACHE_DIR = ROOT / "src" / "lawyer_admin" / "knowledge" / ".refresh-cache"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--source", help="Refresh only the named source.")
    p.add_argument("--sources-file", default=str(DEFAULT_SOURCES_FILE))
    args = p.parse_args(argv)

    sources = yaml.safe_load(Path(args.sources_file).read_text(encoding="utf-8"))
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    failures = 0
    today = date.today().isoformat()
    for src in sources.get("sources", []):
        name = src["name"]
        if args.source and args.source != name:
            continue
        url = src["url"]
        out_path = CACHE_DIR / f"{name}.raw"
        try:
            print(f"[{today}] Fetching {name} <- {url}")
            r = httpx.get(
                url,
                timeout=30.0,
                follow_redirects=True,
                headers={"User-Agent": "lawyer-admin-agent/0.1"},
            )
            r.raise_for_status()
            out_path.write_text(r.text, encoding="utf-8")
            print(f"  → wrote {out_path.relative_to(ROOT)} ({len(r.text):,} chars)")
        except Exception as exc:
            print(f"  !! failed: {exc}", file=sys.stderr)
            failures += 1

    print(f"\nDone. Cache at: {CACHE_DIR.relative_to(ROOT)}")
    print("Diff manually against the curated .md files before committing.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
