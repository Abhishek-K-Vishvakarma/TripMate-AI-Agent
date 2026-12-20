## New chat continuation instructions

# PROJECT CONTEXT — BITCOT AI ASSIGNMENT

**Project Name:** TripMate AI Travel Assistant  
**Purpose:** Bitcot Technical Assessment  
**Status:** Implementation complete; Loom video pending  
**Last Updated:** 19 December 2026

---

## 1. PROJECT OVERVIEW

Build an intelligent AI-powered travel assistant named TripMate.

The application should understand user travel requests, dynamically select appropriate tools, retrieve relevant destination information using RAG, and coordinate multiple tools to generate useful travel recommendations.

The application must demonstrate practical Agentic AI, RAG, tool orchestration, error handling, and structured execution traces.

**Application Type:** Terminal-based Python backend.  
**Frontend:** Not required.

## 2. CORE ASSIGNMENT REQUIREMENTS

The project must implement the following capabilities:

### A. Agent Orchestration
- Build an agent using LangGraph.
- Understand user queries.
- Dynamically select appropriate tools.
- Coordinate tool execution.
- Produce a final response based on tool results.

### B. RAG — Destination Knowledge
- Implement Retrieval-Augmented Generation.
- Load the provided destination guide documents.
- Generate embeddings.
- Store and retrieve relevant information using ChromaDB.
- Use Sentence Transformers for embeddings.
- Answer destination-related questions using retrieved knowledge.

### C. Weather Integration
- Integrate a real weather API.
- Use Open-Meteo.
- Fetch relevant weather information for destinations.
- Handle API failures gracefully.

### D. Multi-Tool Workflow
Implement a travel packing workflow that combines multiple capabilities.

Example:
1. Understand the destination and travel request.
2. Retrieve destination information using RAG.
3. Fetch weather information.
4. Generate packing recommendations based on both results.
5. Return a structured response.

### E. Scope and Error Handling
- Handle irrelevant queries.
- Handle missing information.
- Handle tool failures.
- Handle API errors.
- Avoid unsupported claims.

### F. Structured Execution Traces
- Record agent decisions.
- Track selected tools.
- Track tool execution.
- Capture errors.
- Make execution understandable and traceable.

## 3. PROVIDED REFERENCE DOCUMENTS

The assignment includes a four-city destination guide pack:

- Bangkok, Thailand
- Barcelona, Spain
- Reykjavik, Iceland
- Tokyo, Japan

Known reference filename:
- bangkok.txt

Other destination filenames and their complete contents must be verified against the original assignment files.

These documents are the primary knowledge sources for the RAG implementation.

Do not invent destination information that is not supported by the provided documents or reliable external data.

## 4. TECHNOLOGY STACK

| Component | Technology |
|---|---|
| Language | Python 3.10+ |
| Agent Framework | LangGraph |
| LLM | Google Gemini API (default gemini-2.5-flash, set via GEMINI_MODEL) |
| Vector Database | ChromaDB |
| Embeddings | Sentence Transformers |
| Weather API | Open-Meteo |
| Testing | Pytest |
| Version Control | Git |
| Repository | GitHub |

No frontend is required.

## 5. DEVELOPMENT ENVIRONMENT

Current setup reported by the developer:

- Python: Installed
- Git: Installed
- Virtual Environment: Created

The actual dependency installation and API configuration status must be verified before implementation.

## 6. REQUIRED PROJECT DELIVERABLES

The final submission must include:

1. Working TripMate AI application.
2. Agent orchestration using LangGraph.
3. RAG implementation using destination documents.
4. Weather API integration.
5. Multi-tool packing workflow.
6. Scope and error handling.
7. Structured execution traces.
8. Automated tests using Pytest.
9. Complete README.md.
10. Architecture diagram.
11. GitHub repository.
12. Loom demonstration video of 5–8 minutes.

## 7. DEVELOPMENT CONSTRAINTS

- Prioritize completing a working assignment quickly.
- Available development time: Saturday and Sunday only.
- Submission target: Monday.
- Loom video is mandatory.
- Follow a practical, incremental development approach.
- Do not waste time building an unnecessary frontend.
- Keep implementation understandable and demonstrable.
- Test each major feature before proceeding.

## 8. DEVELOPER LEARNING PREFERENCES

When guiding development:

- Work ONE STEP AT A TIME.
- Explain concepts in simple Hinglish.
- Provide exact file paths.
- Provide complete, copy-paste-ready code.
- Explain what each important component does.
- Wait for confirmation before moving to the next step.
- Do not assume a feature is implemented without verification.
- Do not skip testing.

## 9. IMPORTANT TECHNICAL DECISIONS

Currently selected:

- LangGraph for agent orchestration.
- Gemini for LLM reasoning.
- ChromaDB for vector storage.
- Sentence Transformers for embeddings.
- Open-Meteo for weather data.
- Pytest for automated testing.
- Terminal-based interface.

Do not change these decisions without explaining a strong technical reason first.

## 10. CURRENT PROJECT STATUS

### Completed
- Assignment requirements discussed.
- Technology stack selected.
- Python installed.
- Git installed.
- Virtual environment created.
- Reference destination files received.

### Not Yet Verified / Pending
- Original destination file inventory.
- Dependency installation.
- Gemini API configuration.
- Project source structure.
- Document loading and preprocessing.
- Embedding generation.
- ChromaDB integration.
- RAG retrieval.
- LangGraph agent.
- Weather tool.
- Multi-tool workflow.
- Error handling.
- Execution tracing.
- Automated tests.
- README.
- Architecture diagram.
- GitHub publication.
- Loom recording.

No implementation should be marked complete until it is actually tested.

## 11. IMMEDIATE NEXT STEP

Begin by verifying the existing project directory, destination reference documents, Python version, and virtual environment.

Then create the initial Python project structure and install the required dependencies.

Continue development incrementally from this point.

---

**MASTER RULE:** This document is the project's source of truth. Update it whenever major requirements, technical decisions, or project architecture change.