# Competitive Landscape Scan

Narrow scan date: 2026-05-23. Sources were public GitHub search results and public repository READMEs. The goal was not to exhaust the market. It was to identify a practical peer set around legal AI agents, legal RAG, contract analysis, document automation, and legal benchmarks.

## Executive summary

Open-source legal AI is active, but most projects cluster into one of three shapes:

- Single-jurisdiction Q&A or RAG assistants over statutes, case law, or uploaded documents.
- Contract review datasets and benchmarks rather than end-user admin agents.
- Curated lists that map the space but do not implement workflows.

The strongest overlap is with `Paparusi/legal-ai-agent`, `glamboyosa/lawyergpt`, and `Teeeeen/legal_rag`: they combine legal documents, RAG, and app-like workflows. Even there, the common pattern is broad legal chat or document Q&A. It is rarer to find a self-contained legal admin agent that combines bundled law, templates, deterministic validators, local Ollama structured output, and seven routine office tasks in one repo.

## Candidate table

| Category | Repo | Stars | Pushed | Lang | Scope | Covered capabilities | Local/Ollama | Bundled legal knowledge | Jurisdiction | License | Strength / weakness vs this repo |
| --- | --- | ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Direct / near | [Paparusi/legal-ai-agent](https://github.com/Paparusi/legal-ai-agent) | 179 | 2026-03-21 | Python | VS Code-style legal research, contract review, and document drafting app. | Document summary, demand/drafting, contract review | Unclear | Partial | Vietnam | MIT in README | Strong UI and contract-review framing; less focused on deterministic admin workflows. |
| Direct / near | [glamboyosa/lawyergpt](https://github.com/glamboyosa/lawyergpt) | 24 | 2026-05-22 | TypeScript | Legal document upload, processing, embeddings, and query platform. | Document summary, legal Q&A | Local dev, not Ollama | Partial | Nigeria | Unclear | Good full-stack document workflow; narrower than seven admin capabilities. |
| Direct / near | [Teeeeen/legal_rag](https://github.com/Teeeeen/legal_rag) | 15 | 2026-04-27 | Python | Lightweight local legal RAG with Qwen3, BGE-M3, ChromaDB, FastAPI, and React. | Document summary, legal Q&A | Yes | Partial | China | Unclear | Strong local-first RAG pattern; not a multi-task legal admin assistant. |
| Direct / near | [pengxiao-song/LaWGPT](https://github.com/pengxiao-song/LaWGPT) | 6,045 | 2024-06-11 | Python | Chinese legal LLM tuning and legal instruction data. | Legal Q&A, drafting support | Partial/local weights | Yes | China | Unclear | Huge model/dataset reference; less useful as an app workflow template. |
| Direct / near | [harshitv804/LawGPT](https://github.com/harshitv804/LawGPT) | 66 | 2024-04-24 | Python | RAG attorney chatbot over Indian Penal Code data using Streamlit and LangChain. | Legal Q&A, document-grounded answers | No | Yes | India | Unclear | Clear RAG demo over a legal corpus; cloud API dependent and narrower scope. |
| Direct / near | [ayuugoyal/lawgpt](https://github.com/ayuugoyal/lawgpt) | 6 | 2026-04-01 | TypeScript | RAG legal assistant for document-backed legal guidance. | Legal Q&A, document summary | Unclear | Partial | General / unclear | Unclear | Simple RAG assistant framing; limited visible admin workflow coverage. |
| Direct / near | [saintzema/legal-ai-agent](https://github.com/saintzema/legal-ai-agent) | 14 | 2024-12-23 | Unclear | Streamlit multi-agent legal team for document analysis, research, risk, and compliance. | Document summary, contract review, risk review | Unclear | No | General / unclear | Unclear | Strong multi-agent demo; relies more on web search and role prompts than bundled law. |
| Direct / near | [arulkumarann/legalRAG](https://github.com/arulkumarann/legalRAG) | 11 | 2025-04-08 | Python | FastAPI RAG system for legal document retrieval and analysis with Pinecone and Groq. | Document summary, legal Q&A | No | Partial | General / unclear | Unclear | Clean API architecture; hosted vector/model dependencies reduce offline story. |
| Direct / near | [gaeldatascience/iattorney-french-legal-rag](https://github.com/gaeldatascience/iattorney-french-legal-rag) | 20 | 2025-08-06 | Python | French legal RAG assistant using Flask, LangChain, FAISS, OpenAI, and legal-code data. | Legal Q&A, document-grounded answers | No | Yes | France | Unclear | Good jurisdiction-specific legal corpus; no admin task suite. |
| Direct / near | [miles2005-web/eu-ai-act-legal-rag-prototype](https://github.com/miles2005-web/eu-ai-act-legal-rag-prototype) | 32 | 2026-04-11 | Python | EU AI Act compliance navigator with legal-structure-aware RAG. | Document summary, compliance analysis | No | Yes | EU AI Act | Unclear | Excellent structure-aware chunking example; narrow regulation-specific use case. |
| Direct / near | [The-AI-Alliance/bartlebot](https://github.com/The-AI-Alliance/bartlebot) | 7 | 2025-06-06 | Python | Case-law focused legal AI agent. | Legal research / Q&A | Unclear | Partial | Case law / unclear | Apache-2.0 | Useful case-law agent reference; not a drafting or admin workflow tool. |
| Partial tool | [TheAtticusProject/cuad](https://github.com/TheAtticusProject/cuad) | 507 | 2023-07-13 | Python | Contract Understanding Atticus Dataset for legal contract review. | Contract review, clause extraction | No | Yes, dataset | Contracts / mostly commercial | Unclear | Essential benchmark for contract review; dataset, not an assistant. |
| Partial tool | [zeroentropy-ai/legalbenchrag](https://github.com/zeroentropy-ai/legalbenchrag) | 187 | 2025-05-30 | Python | IR benchmark for legal contract understanding questions. | Retrieval evaluation, contract review | No | Yes, benchmark data | Contracts | Unclear | Strong retrieval-eval design; not end-user automation. |
| Partial tool | [openlegaldata/oldp](https://github.com/openlegaldata/oldp) | 144 | 2026-05-20 | Python | Open Legal Data Platform for courts, cases, and legal data browsing. | Legal research data source | Local web app | Yes | Germany / open legal data | Unclear | Strong structured legal-data platform; outside daily admin automation. |
| Partial tool | [worldwidelaw/legal-sources](https://github.com/worldwidelaw/legal-sources) | 243 | 2026-05-15 | Python | Collection scripts for open legal data from 110+ countries. | Knowledge ingestion source | Yes, scripts | Yes, source collectors | Global | Unclear | Valuable corpus-building reference; not an agent or workflow app. |
| Research / dataset | [HazyResearch/legalbench](https://github.com/HazyResearch/legalbench) | 583 | 2026-03-30 | Python | Benchmark suite for legal reasoning in foundation models. | Evaluation only | No | Yes, tasks | Multi-jurisdiction / task-specific | Mixed/task-level | Best broad eval reference; does not solve admin workflows. |
| Research / dataset | [coastalcph/lex-glue](https://github.com/coastalcph/lex-glue) | 252 | 2025-07-23 | Python | Legal language understanding benchmark across multiple legal NLP tasks. | Classification, contract NLP eval | No | Yes, benchmark data | Mostly EU / US / English legal datasets | Unclear | Important NLP baseline; pre-LLM benchmark orientation. |
| Curated list | [CSHaitao/Awesome-LegalAI-Resources](https://github.com/CSHaitao/Awesome-LegalAI-Resources) | 303 | 2023-07-15 | None | Curated LegalAI datasets, models, papers, and resources. | Reference only | N/A | N/A | Global | Unclear | Useful map of datasets and models; not implementation. |
| Curated list | [Vaquill-AI/awesome-legaltech](https://github.com/Vaquill-AI/awesome-legaltech) | 86 | 2026-05-18 | None | Curated LegalTech resources, including AI, datasets, MCP servers, and tools. | Reference only | N/A | N/A | Global | Unclear | Current and broad ecosystem list; not a working product. |
| Curated list | [aiagenta2z/LawAgent](https://github.com/aiagenta2z/LawAgent) | 21 | 2024-12-25 | None | List of law and legal AI agent resources. | Reference only | N/A | N/A | Global | Unclear | Helpful product landscape links; less structured than benchmark repos. |

## Categories

### Direct / near overlap

These repos are closest to this project because they expose legal assistants or legal RAG apps: `Paparusi/legal-ai-agent`, `glamboyosa/lawyergpt`, `Teeeeen/legal_rag`, `harshitv804/LawGPT`, `gaeldatascience/iattorney-french-legal-rag`, and `miles2005-web/eu-ai-act-legal-rag-prototype`.

Common pattern: upload or ingest legal text, embed it, retrieve chunks, then answer or summarize. The stronger projects are jurisdiction-aware, but usually for one task family such as statute Q&A, case-law Q&A, contract review, or compliance navigation.

### Partial tools

`TheAtticusProject/cuad`, `zeroentropy-ai/legalbenchrag`, `openlegaldata/oldp`, and `worldwidelaw/legal-sources` matter because they show how to structure legal corpora and evaluate retrieval, even though they are not end-user admin agents.

### Research / datasets

`HazyResearch/legalbench`, `coastalcph/lex-glue`, CUAD, and LegalBench-RAG are the relevant evaluation references. They are useful for future test design, especially for contract review, retrieval precision, and legal reasoning tasks.

### Curated lists

`CSHaitao/Awesome-LegalAI-Resources`, `Vaquill-AI/awesome-legaltech`, and `aiagenta2z/LawAgent` are useful discovery surfaces. They should be treated as input maps, not competitors.

## Differentiation

This repo appears rare in combining all of the following:

- Singapore-aware workflow support alongside England and Wales examples, rather than only US, China, India, France, Nigeria, or EU-law examples.
- Bundled legal knowledge as version-controlled statutes, clauses, templates, and disclaimers, instead of depending only on web search or uploaded user documents.
- Seven routine legal admin tasks in one agent: intake, NDA generation, letter of demand, document summary, deadline calculator, billable time narrative, and conflict check.
- Deterministic validators for things the LLM should not be trusted to improvise, especially date math, placeholder completion, duration preservation, and hallucination checks.
- Local-first Ollama support with provider-aware structured output, so the same capability interface can run through Anthropic, OpenAI, or a local model.

## What to borrow

- From `Paparusi/legal-ai-agent`: a more visual contract-review experience with clause highlighting and risk categories.
- From `Teeeeen/legal_rag`: legal-structure-aware chunking tuned to articles, sections, clauses, and cross-references.
- From `zeroentropy-ai/legalbenchrag`: retrieval evaluation that scores precision and recall against exact source spans.
- From `miles2005-web/eu-ai-act-legal-rag-prototype`: a narrow compliance navigator flow where the user describes a situation and receives a structured assessment.
- From `worldwidelaw/legal-sources`: standardized ingestion scripts and source manifests for adding future jurisdictions without hand-editing every corpus file.

## Punchline for skeptic

The open-source landscape already proves that legal RAG, legal LLM tuning, contract review datasets, and document assistants are real. What is less common is the boring but valuable middle: a local-first, jurisdiction-aware admin agent with bundled legal materials, deterministic validators, and multiple routine back-office tasks in one place. That is the gap this repo is targeting.
