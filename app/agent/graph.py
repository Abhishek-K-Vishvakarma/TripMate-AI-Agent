"""LangGraph wiring: validate_input -> agent <-> tools -> END."""
import operator
from typing import Annotated, Any

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import MAX_TOOL_ROUNDS, agent_node, tool_node, validate_input
from app.agent.state import AgentState


def _route_after_validate(state: AgentState) -> str:
    return "agent" if state.get("status") == "ok" else END


def _route_after_agent(state: AgentState) -> str:
    if state.get("status") == "error":
        return END
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None) and state.get("iterations", 0) <= MAX_TOOL_ROUNDS:
        return "tools"
    return END


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("validate_input", validate_input)
    g.add_node("agent", agent_node)
    g.add_node("tools", tool_node)
    g.add_edge(START, "validate_input")
    g.add_conditional_edges("validate_input", _route_after_validate, {"agent": "agent", END: END})
    g.add_conditional_edges("agent", _route_after_agent, {"tools": "tools", END: END})
    g.add_edge("tools", "agent")
    return g.compile()