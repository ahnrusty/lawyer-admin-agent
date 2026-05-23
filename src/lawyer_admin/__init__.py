"""lawyer_admin: an MVP demonstrating that routine legal admin work can be automated.

The package is organised into layers:

    knowledge/     bundled, version-controlled legal knowledge (statutes, clauses, templates)
    retrieval/     embeds + indexes the knowledge base, retrieves grounded snippets
    validation/    deterministic validators per capability (run before/after the LLM)
    capabilities/  the seven user-facing capabilities (intake, NDA, demand letter, etc.)
    ui/            Streamlit UI
    cli.py         Typer CLI

The architecture intentionally treats the LLM as a reasoning engine over a bundled
knowledge base, not as a source of legal truth. See docs/ARCHITECTURE.md.
"""

__version__ = "0.1.0"
__author__ = "ahnrusty"
