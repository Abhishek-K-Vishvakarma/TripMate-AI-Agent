import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.logging_config import setup_logging
from app.agent.graph import build_graph
from app.main import run_query, print_trace, save_trace

setup_logging()
graph = build_graph()
queries = sys.argv[1:] or [
    "What should I pack for Reykjavik next week?",
    "What should I pack for Tokyo in March?",
    "Is it safe?",
    "What's the weather in Bangkok?",
    "Write me a Python function to sort a list",
]
for q in queries:
    print("\n" + "=" * 70 + "\nYou:", q)
    r = run_query(graph, q)
    print("\nTripMate:", r["response"])
    print_trace(r)
    save_trace(r)