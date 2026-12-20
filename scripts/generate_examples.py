"""Run the README example scenarios and save real traces to docs/."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agent.graph import build_graph
from app.config import PROJECT_ROOT
from app.logging_config import setup_logging
from app.main import run_query

FENCE = "`" * 3
SCENARIOS = [
    ("Multi-tool: packing (guide + weather)", "What should I pack for Reykjavik next week?"),
    ("Single tool: destination guide only", "Do I need a visa for Tokyo?"),
    ("Out of scope: no tool called", "Can you book me a flight to Tokyo?"),
    ("Unknown destination: graceful handling", "visa for Paris"),
]


def fmt_trace(trace):
    lines = []
    for ev in trace:
        kind = ev["event"]
        if kind == "tool_call":
            lines.append(f"tool: {ev['tool']} {json.dumps(ev['args'], ensure_ascii=False)}")
            lines.append(f"  why: {ev['reason'] or '-'} | status: {ev['status']} | {ev['duration_ms']} ms")
            if ev.get("error"):
                lines.append(f"  error: {ev['error']}")
        elif kind == "agent_decision":
            extra = f" -> {', '.join(ev['tools'])}" if ev.get("tools") else ""
            lines.append(f"agent: {ev['decision']}{extra} ({ev['llm_ms']} ms)")
        else:
            d = {k: v for k, v in ev.items() if k not in ("ts", "event")}
            lines.append(f"{kind}: {d}")
    return "\n".join(lines)


setup_logging()
graph = build_graph()
docs = PROJECT_ROOT / "docs"
docs.mkdir(exist_ok=True)
md = ["# Example runs", "", "Real output captured by `scripts/generate_examples.py`.", ""]
raw = []
for i, (title, query) in enumerate(SCENARIOS, 1):
    r = run_query(graph, query)
    raw.append(r)
    md += [f"## {i}. {title}", "", f"**Input:** `{query}`", "",
           "**Trace:**", "", FENCE, fmt_trace(r["trace"]),
           f"final status: {r['status']} | total: {r['duration_ms']} ms", FENCE, "",
           "**Output:**", "", r["response"], ""]
    print(f"{i}. {title}: status={r['status']} total={r['duration_ms']} ms tools={[e['tool'] for e in r['trace'] if e['event']=='tool_call']}")

(docs / "example_runs.md").write_text("\n".join(md), encoding="utf-8")
with open(docs / "example_traces.jsonl", "w", encoding="utf-8") as f:
    for r in raw:
        f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
print("saved docs/example_runs.md and docs/example_traces.jsonl")