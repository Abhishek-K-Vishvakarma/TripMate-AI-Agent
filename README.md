# TripMate - AI Travel Assistant (Agentic AI + RAG)

**Demo video (Loom):** https://www.loom.com/share/628c0a5803494208a90372731824e179

TripMate answers natural-language travel questions (visa/entry notes, best time to visit, weather, packing, safety, local customs). An LLM agent built with **LangGraph** decides, per query, which tool(s) to call (if any), calls them in a sensible order, and writes one grounded answer. Every run produces a structured execution trace.

**Stack:** Python 3.10+ (developed on 3.12), LangGraph, Google Gemini (`gemini-2.5-flash` by default), ChromaDB, Sentence Transformers (`all-MiniLM-L6-v2`), Open-Meteo, pytest.

## Features

- **Dynamic tool selection by the LLM**, with no keyword routing. Single-tool, multi-tool and no-tool queries are decided by the model from the tool schemas.
- **RAG destination tool** over 4 city guides (Bangkok, Barcelona, Reykjavik, Tokyo): section-level chunks, embeddings in ChromaDB, optional city filter, similarity threshold.
- **Weather tool** (Open-Meteo, keyless): a real forecast within ~15 days; otherwise a clearly labelled 3-year historical average (month names or far-off dates).
- **Multi-tool packing flow**: guide tips plus weather, with "From the guide" items kept separate from "Suggested extras" so nothing is falsely attributed to the guide.
- **Scope awareness**: refuses booking and unrelated requests without calling tools; asks for clarification on vague queries.
- **Error handling**: bad input, unknown city, missing weather data, weather timeouts, vector-store failure, LLM failure, tool crashes, runaway tool loops.
- **Structured traces**: each run records the query, agent decisions, tool name/args/reason/status/duration and errors. API keys are never logged.

## Setup

Requirements: Python 3.10+, Git, a free Gemini API key (https://aistudio.google.com/apikey).

```powershell
git clone https://github.com/Abhishek-K-Vishvakarma/TripMate-AI-Agent.git
cd TripMate-AI-Agent
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# edit .env and set GOOGLE_API_KEY
python -m app.main
```

On macOS/Linux use `source venv/bin/activate` and `cp .env.example .env`.

Configuration (`.env`):

| Variable | Default | Meaning |
|---|---|---|
| `GOOGLE_API_KEY` | - | Gemini API key (never committed) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | If Google retires a model name you get a 404; change this value, no code change needed |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence Transformers model |
| `LOG_LEVEL` | `INFO` | Log level for `logs/tripmate.jsonl` |
| `WEATHER_TIMEOUT_SECONDS` | `8` | Timeout for Open-Meteo calls |

The first query downloads the embedding model (~90 MB) and builds the ChromaDB index in `vectorstore/` (20 chunks). Both are cached afterwards.

Run the tests: `python -m pytest tests -q`
Regenerate the example runs: `python scripts\generate_examples.py`

## Project structure

```
app/
  main.py               CLI, trace printing and persistence
  config.py             settings from environment
  logging_config.py     JSON structured logging
  agent/                graph.py, nodes.py, state.py, prompts.py, tool_defs.py
  rag/                  ingestion.py (chunking), embeddings.py, retriever.py
  tools/                destination_tool.py
  weather/              weather_tool.py
data/                   4 destination guides
tests/                  unit/ and integration/
docs/                   architecture.md, example_runs.md, example_traces.jsonl
scripts/                generate_examples.py, run_samples.py, check_gemini.py
```

## Architecture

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

### Request flow (packing example)

1. The CLI sends the query to the graph. `validate_input` rejects only empty or oversized input; scope and intent are left to the LLM.
2. The `agent` node sends the system prompt (with today's date), the conversation and the two tool schemas to Gemini.
3. Gemini returns tool calls for `search_destination_guide` (city, descriptive query) and `get_weather_forecast` (city, ISO date), each with a `reason`.
4. The `tools` node runs them. Each tool validates its input, never raises, and returns a dict with a `status`. Every call is traced with arguments, reason, status and duration.
5. Results go back to the `agent` node. Gemini writes the final answer.
6. If Gemini requests no tools (out-of-scope or ambiguous query), the graph ends immediately. A limit of 5 tool rounds stops runaway loops.
7. The CLI prints the answer and trace and appends the run to `logs/traces.jsonl`.

### Layers

| Layer | Files | Responsibility |
|---|---|---|
| Interface | `app/main.py` | CLI loop, trace printing, trace persistence |
| Orchestration | `app/agent/graph.py`, `nodes.py`, `state.py`, `prompts.py` | Graph wiring, routing, LLM calls, tool execution, tracing |
| Tool schemas | `app/agent/tool_defs.py` | What the LLM sees; thin wrappers over real tools |
| Tools | `app/tools/destination_tool.py`, `app/weather/weather_tool.py` | Validation, error statuses, business logic |
| RAG | `app/rag/*` | Chunking, embeddings, vector store, retrieval |
| Config / logging | `app/config.py`, `app/logging_config.py` | Environment settings, JSON logs |

## Tool schemas (as given to the LLM)

Both are defined in `app/agent/tool_defs.py` as thin wrappers over the real implementations. The `reason` argument exists so the trace records the model's own rationale for each call; it is stripped before the tool runs.

**`search_destination_guide(query: str, city: str = "", reason: str = "") -> dict`**

> Search the TripMate destination guides (Bangkok, Barcelona, Reykjavik, Tokyo). Use for: visa and entry notes, best time to visit, local customs, packing tips, safety and health. Write a descriptive query (e.g. "what to pack for cold, wet weather"), not a single word. ALWAYS pass `city` when the user names a destination. Returns chunks with their source file. Answer only from the returned chunks.

Returns `{"status": "ok" | "no_results" | "unknown_destination" | "invalid_input" | "error", "chunks": [{text, city, section, source, distance}], "disclaimer": ...}`.

**`get_weather_forecast(city: str, date_or_month: str, reason: str = "") -> dict`**

> Get weather for a city. Use for weather questions and for packing advice, which should reflect real conditions. `date_or_month` must be either an ISO date (YYYY-MM-DD) or a month name (e.g. "March"). Convert phrases like "next week" or "this Friday" to an ISO date using today's date from the system prompt. Dates within ~15 days give a real forecast; further dates and months give a clearly labelled historical average.

Returns `{"status": "ok" | "not_found" | "invalid_input" | "error", "data_type": "forecast" | "historical_average", "conditions", "avg_high_c", "avg_low_c", "temp_range_c", "rainy_day_share", "snowy_day_share", "max_wind_kmh", "note"}`. Failures return a status and message instead of raising.

## Example runs

### 1. Multi-tool: packing (guide + weather)

**Input:** `What should I pack for Reykjavik next week?`

**Trace:**

```
input_accepted: {'query': 'What should I pack for Reykjavik next week?'}
agent: call_tools -> search_destination_guide, get_weather_forecast (2704 ms)
tool: search_destination_guide {"query": "what to pack clothing gear", "city": "Reykjavik"}
  why: Retrieve official packing tips from the Reykjavik guide. | status: ok | 1432 ms
tool: get_weather_forecast {"city": "Reykjavik", "date_or_month": "2026-12-27"}
  why: Get the weather forecast for next week to provide weather-based packing extras. | status: ok | 1324 ms
agent: final_answer (2593 ms)
final status: ok | total: 8060 ms
```

**Output:**

Here is what you should pack for your trip to Reykjavik next week, based on the destination guide and the real weather forecast (cold with frequent rain, temperatures ranging from about -3°C to 2°C):

### From the guide (Reykjavik guide, Packing Tips)
* Waterproof and windproof outer layers (strongly recommended)
* Warm layers
* Hat and gloves (essential in winter)
* Sturdy waterproof footwear (recommended for exploring natural sites)

### Suggested extras based on the weather
* Thermal base layers (tops and bottoms) to stay warm in sub-zero and freezing temperatures
* An extra pair of socks and boots, in case your footwear gets wet from the frequent rain
* A sturdy windproof umbrella or a reliable rain cover for your day bag

### 2. Single tool: destination guide only

**Input:** `Do I need a visa for Tokyo?`

**Trace:**

```
input_accepted: {'query': 'Do I need a visa for Tokyo?'}
agent: call_tools -> search_destination_guide (3512 ms)
tool: search_destination_guide {"city": "Tokyo", "query": "visa and entry requirements"}
  why: Check visa and entry requirements for Tokyo. | status: ok | 34 ms
agent: final_answer (2590 ms)
final status: ok | total: 6139 ms
```

**Output:**

According to the Tokyo guide (Visa & Entry section), many nationalities—including most EU countries, the UK, the US, Canada, and Australia—can enter Japan visa-free for short tourist stays (typically up to 90 days), though exact allowances vary by passport. Travelers generally need a valid passport with sufficient remaining validity and often a return or onward ticket.

*Please note: These guides are simplified reference notes and not authoritative visa advice. Be sure to verify official requirements with official government sources before travelling.*

### 3. Out of scope: no tool called

**Input:** `Can you book me a flight to Tokyo?`

**Trace:**

```
input_accepted: {'query': 'Can you book me a flight to Tokyo?'}
agent: final_answer (2753 ms)
final status: ok | total: 2755 ms
```

**Output:**

I cannot book flights, hotels, or tickets, as I am unable to make payments or take action in the world. 

However, I can help you with travel preparation for Tokyo, such as checking visa and entry notes, the best time to visit, weather forecasts, packing advice, safety tips, and local customs. Let me know if you would like help with any of those!

### 4. Unknown destination: graceful handling

**Input:** `visa for Paris`

**Trace:**

```
input_accepted: {'query': 'visa for Paris'}
agent: call_tools -> search_destination_guide (2236 ms)
tool: search_destination_guide {"query": "visa entry requirements", "city": "Paris"}
  why: Check visa and entry notes for Paris. | status: unknown_destination | 2 ms
  error: 'Paris' is not covered by my destination guides.
agent: final_answer (866 ms)
final status: ok | total: 3107 ms
```

**Output:**

Paris is not covered by my destination guides (the available cities are Bangkok, Barcelona, Reykjavik, and Tokyo). Therefore, I cannot provide visa or entry information for Paris from the guide. Please remember to verify visa requirements with official government sources.

## Testing

`python -m pytest tests -q` runs 34 tests with no network and no API key needed.

| Category | File | What it checks |
|---|---|---|
| Weather tool | `tests/unit/test_weather_tool.py` | forecast vs historical, unknown city, invalid input, timeout, incomplete data (Open-Meteo mocked) |
| RAG | `tests/unit/test_rag.py` | chunking, retrieval relevance, city filter, irrelevant query returns nothing, vector-store failure |
| Destination tool | `tests/unit/test_destination_tool.py` | statuses: ok, unknown destination, no results, invalid input, error |
| Tool selection | `tests/unit/test_tool_selection.py` | single-tool, no-tool, ambiguous, multi-tool chain, input rejection |
| Error handling | `tests/unit/test_error_handling.py` | LLM failure, weather failure, tool exception, unknown tool name, loop limit |
| Integration | `tests/integration/test_packing_flow.py` | full packing flow: real graph, real RAG and weather-tool code; only HTTP and the LLM are faked |

**What the tests do not cover:** the LLM is replaced by a scripted fake, so these tests verify our orchestration (routing, execution, tracing, error paths), not Gemini's decision quality. Decision quality is shown by the real captured runs in `docs/example_runs.md`.

## Design decisions and assumptions

- **LangGraph tool-calling loop.** `validate_input -> agent <-> tools -> END`. Intent, scope and tool choice are made by the LLM, not by keyword rules. The only deterministic check is for empty or oversized input.
- **Section-level chunking.** Each guide has 5 fixed sections, so one chunk per section (20 total) keeps a whole topic together. Each chunk is prefixed with city and section so the embedding knows its origin. The "simplified reference document" note is stripped from chunks and surfaced as a disclaimer in tool output instead.
- **City filter plus threshold.** Measured cosine distances showed that a generic word like "visa" can match another city's chunk (a Paris visa query matched Barcelona). So the tool validates the city against the known list before retrieval, and a distance threshold of 0.80 (off-topic queries measured ~0.89+, short travel queries 0.60-0.76) filters junk.
- **Open-Meteo, with honest labelling.** The forecast API only covers about 15 days, so months and far dates use a 3-year historical average from the archive API, labelled "Not a forecast". For packing advice the agent is told to use average highs/lows and rain/snow shares, not whole-period min/max extremes.
- **`reason` argument on tools.** Gemini often returns tool calls with no text, so each schema includes a short `reason` to make the trace explain why a tool was called.
- **Grounding rules in the prompt.** Facts come only from tool results; packing answers split "From the guide" from "Suggested extras"; any question about a named destination goes through the guide tool so coverage is decided by the tool, not the model.
- **Tools never raise.** They return a status dict, and the agent explains failures in plain words.
- **Assumptions:** the guides are simplified assessment material, not authoritative; "next week" is resolved by the LLM from today's date in the system prompt; the model name is configurable because providers retire model names.

## Known limitations

- Each CLI query is independent; there is no conversation memory across turns.
- Coverage is 4 cities. Other cities get an "unknown destination" answer for guide questions (weather still works for any city Open-Meteo can geocode).
- Geocoding uses the first Open-Meteo match, so an ambiguous name could resolve to the wrong place.
- Historical averages use only the last 3 years, so they are rough, and the min/max range reflects extremes.
- Visa notes are not nationality-specific because the source guides are generic.
- LLM latency is outside our control. During development a newer Gemini model took 20 to 190 seconds for trivial calls, while `gemini-2.5-flash` answered agent queries in about 3 to 10 seconds. The client has a 60 s timeout and 2 retries.
- Answers are non-deterministic; the same question can be worded or dated differently ("next week" resolved to different days in different runs).
- The "reason" in traces is the model's self-reported rationale, not a guaranteed explanation of its internal reasoning.
- No automatic fallback model if the primary model is rate limited.

## Future improvements

- Conversation memory so follow-ups like "and the weather there?" work.
- Automatic fallback to a second model on rate limits or outages.
- Ask for nationality on visa questions, and link to official sources.
- Disambiguate geocoding results (country hint).
- Streaming responses and a small web UI.
- Evaluation set of labelled queries to track tool-selection accuracy against the real LLM over time.
- Cache the weather and retrieval results (see below).

## Scalability considerations (discussion only)

**RAG from 4 cities to several hundred.** Chunking by section already scales linearly, and ChromaDB handles hundreds of thousands of vectors, so the main change is operational: ingest incrementally (hash each file and re-embed only changed ones), keep `city` and `section` metadata filters, and move to a server-mode or managed vector database if several app instances need to share the index. Retrieval quality is the larger risk: with hundreds of cities a generic query without a city name would match many similar chunks, so I would add hybrid search (BM25 plus vectors), a re-ranker on the top results, and an entity-resolution step that maps the user's place name to a city ID before the vector search. The hardcoded city list in the prompt would be replaced by a lookup tool.

**Avoiding redundant tool and LLM calls.** Cache tool results by normalized arguments: weather by (city, date) with a short TTL (a few hours for forecasts, long for historical averages), and retrieval by (city, query embedding bucket). Add a semantic response cache: embed the incoming question, and if a near-identical question was answered recently with the same tool inputs, return the stored answer. Deduplicate identical tool calls within a single run.

**Reducing LLM cost at higher volume.** Route by difficulty: a small, cheap model handles tool selection and simple lookups, and a larger model is used only for complicated multi-tool synthesis. Keep the system prompt short and stable so provider prompt caching applies, return compact tool results (only the top chunks, only the weather fields needed), cap output length, and answer the most frequent questions (for example, visa for a covered city) from the cache without any LLM call.

**Keeping tool-selection latency low as tools grow.** Passing dozens of tool schemas in every request raises both latency and misrouting. Group tools by domain and run a cheap first-stage router (embedding similarity against tool descriptions, or a small classifier) to pick the top few candidate tools before the main LLM call. Keep tool descriptions short and distinct, run independent tool calls in parallel (the model can already request several at once), and set per-tool timeouts so a slow tool cannot stall the whole request.
