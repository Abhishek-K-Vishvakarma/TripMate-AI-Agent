# Architecture

## Component diagram

```mermaid
flowchart TD
    U[User - terminal CLI<br/>app/main.py] --> V

    subgraph AGENT[Agent / Orchestrator - LangGraph, app/agent]
        V[validate_input<br/>empty / too-long checks only] -->|accepted| A[agent node<br/>LLM decides intent, scope and tools]
        V -->|rejected| END1([END])
        A -->|tool calls requested| T[tools node<br/>runs tools, records trace]
        T --> A
        A -->|final answer or error| END2([END])
    end

    A <-->|prompt + tool schemas| LLM[(Gemini API<br/>gemini-2.5-flash)]

    T --> RAG[search_destination_guide<br/>app/tools/destination_tool.py]
    T --> WX[get_weather_forecast<br/>app/weather/weather_tool.py]

    RAG --> RET[Retriever<br/>app/rag/retriever.py]
    RET --> EMB[Sentence Transformers<br/>all-MiniLM-L6-v2]
    RET --> VS[(ChromaDB<br/>20 section chunks)]
    DOCS[data/*.txt<br/>4 city guides] -->|ingestion: split by section| VS

    WX --> GEO[Open-Meteo Geocoding]
    WX --> FC[Open-Meteo Forecast<br/>dates within 15 days]
    WX --> AR[Open-Meteo Archive<br/>months / far dates: 3-year average]

    A -.->|events| TR[(Structured trace<br/>logs/traces.jsonl)]
    T -.->|events| TR
```

## Request flow (packing example)

1. The CLI sends the query to the graph. `validate_input` rejects only empty or oversized input.
2. The `agent` node sends the system prompt (with today's date), the conversation and the two tool schemas to Gemini.
3. Gemini returns tool calls for `search_destination_guide` (city, descriptive query) and `get_weather_forecast` (city, ISO date), each with a `reason`.
4. The `tools` node runs them. Each call is validated, never raises, and returns a dict with a `status`. Every call is traced with arguments, reason, status and duration.
5. Results go back to the `agent` node. Gemini writes the final answer, separating guide-sourced items from weather-based extras.
6. If Gemini requests no tools (out-of-scope or ambiguous query), the graph ends immediately. A limit of 5 tool rounds stops runaway loops.
7. The CLI prints the answer and trace and appends the run to `logs/traces.jsonl`.

## Layers

| Layer | Files | Responsibility |
|---|---|---|
| Interface | `app/main.py` | CLI loop, trace printing, trace persistence |
| Orchestration | `app/agent/graph.py`, `nodes.py`, `state.py`, `prompts.py` | Graph wiring, routing, LLM calls, tool execution, tracing |
| Tool schemas | `app/agent/tool_defs.py` | What the LLM sees; thin wrappers over real tools |
| Tools | `app/tools/destination_tool.py`, `app/weather/weather_tool.py` | Validation, error statuses, business logic |
| RAG | `app/rag/*` | Chunking, embeddings, vector store, retrieval |
| Config / logging | `app/config.py`, `app/logging_config.py` | Environment settings, JSON logs |