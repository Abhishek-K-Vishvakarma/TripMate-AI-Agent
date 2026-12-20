"""Terminal interface for TripMate."""
import json
import sys
import time

from app.agent.graph import build_graph
from app.config import get_settings
from app.logging_config import setup_logging


def run_query(graph, query: str) -> dict:
    from langchain_core.messages import HumanMessage
    start = time.perf_counter()
    try:
        state = graph.invoke({"messages": [HumanMessage(content=query)], "trace": []})
    except Exception as exc:  # last-resort guard: the CLI must not crash
        state = {"status": "error", "trace": [{"event": "graph_error", "error": type(exc).__name__}],
                 "final_response": "Something went wrong while handling that request. Please try again."}
    duration_ms = round((time.perf_counter() - start) * 1000)
    return {
        "query": query,
        "status": state.get("status", "error"),
        "response": state.get("final_response") or "I could not complete that request. Please try rephrasing it or asking something simpler.",
        "duration_ms": duration_ms,
        "trace": state.get("trace", []),
    }


def print_trace(result: dict) -> None:
    print("\n--- trace ---")
    for ev in result["trace"]:
        kind = ev["event"]
        if kind == "tool_call":
            print(f"  tool: {ev['tool']} {json.dumps(ev['args'], ensure_ascii=False)}")
            print(f"        why: {ev['reason'] or '-'} | status: {ev['status']} | {ev['duration_ms']} ms")
            if ev.get("error"):
                print(f"        error: {ev['error']}")
        elif kind == "agent_decision":
            extra = f" -> {', '.join(ev['tools'])}" if ev.get("tools") else ""
            print(f"  agent: {ev['decision']}{extra} ({ev['llm_ms']} ms)")
        else:
            details = {k: v for k, v in ev.items() if k not in ("ts", "event")}
            print(f"  {kind}: {details}")
    print(f"  final status: {result['status']} | total: {result['duration_ms']} ms")


def save_trace(result: dict) -> None:
    path = get_settings().logs_dir / "traces.jsonl"
    path.parent.mkdir(exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False, default=str) + "\n")


def main() -> None:
    setup_logging()
    if not get_settings().google_api_key:
        print("GOOGLE_API_KEY is not set. Copy .env.example to .env and add your key.")
        sys.exit(1)
    graph = build_graph()
    print("TripMate - ask about visas, weather, packing, safety or customs. Type 'exit' to quit.")
    while True:
        try:
            query = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if query.lower() in ("exit", "quit"):
            break
        result = run_query(graph, query)
        print(f"\nTripMate: {result['response']}")
        print_trace(result)
        save_trace(result)


if __name__ == "__main__":
    main()