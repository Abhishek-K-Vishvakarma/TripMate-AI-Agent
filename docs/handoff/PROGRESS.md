# PROJECT PROGRESS - BITCOT AI ASSIGNMENT

**Project:** TripMate AI Travel Assistant
**Last Updated:** 20 December 2026
**Overall Status:** Code, tests, README and diagram complete. Loom video pending.

## Status

| Item | Status |
|---|---|
| Environment, config, logging, Git/GitHub | Done |
| RAG (ingestion, embeddings, ChromaDB, retriever) | Done, tested |
| Weather tool (Open-Meteo) | Done, tested |
| Destination tool | Done, tested |
| LangGraph agent and CLI | Done, live-tested |
| Pytest suite | 34 passed |
| Example runs and traces (docs/) | Done |
| Architecture diagram (docs/architecture.md, README) | Done |
| README | Done |
| Loom video (5-8 min) | PENDING |

## Decisions and fixes

- Default model is gemini-2.5-flash: gemini-2.0-flash was retired (404) and gemini-3.8-flash was very slow (20-190 s for trivial calls). Model is configurable via GEMINI_MODEL in .env.
- Retrieval threshold MAX_DISTANCE = 0.80, measured from real distances.
- City is validated against known cities before retrieval (a Paris visa query matched Barcelona).
- Logging bug fixed: extra={"args"} clashed with LogRecord; renamed to tool_args.
- Prompt rules added: packing answers split guide items from weather extras; named-destination questions always go through the guide tool.
- LLM client: timeout=60, max_retries=2. Empty final response gets a fallback message.

## Next action

Record the Loom video (5-8 min): overview, architecture, live demo (single, multi-tool, out-of-scope), code walkthrough, decisions, limitations.