"""LangGraph nodes: validate_input, agent (LLM), tools."""
import time
from datetime import datetime, timezone

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.agent.prompts import build_system_prompt
from app.agent.state import AgentState
from app.agent.tool_defs import TOOLS, TOOLS_BY_NAME
from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger(__name__)

MAX_QUERY_CHARS = 1000
MAX_TOOL_ROUNDS = 5


def _event(kind: str, **fields) -> dict:
    return {"ts": datetime.now(timezone.utc).isoformat(), "event": kind, **fields}


def _text(content) -> str:
    """Gemini returns either a string or a list of content blocks; keep only the text."""
    if isinstance(content, str):
        return content.strip()
    parts = []
    for block in content or []:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
        elif isinstance(block, str):
            parts.append(block)
    return "".join(parts).strip()


_llm = None


def _get_llm():
    global _llm
    if _llm is None:
        s = get_settings()
        _llm = ChatGoogleGenerativeAI(model=s.gemini_model, google_api_key=s.google_api_key, timeout=60, max_retries=2).bind_tools(TOOLS)
    return _llm


def validate_input(state: AgentState) -> dict:
    """Deterministic input checks only. Scope/intent is decided by the LLM."""
    last = state["messages"][-1]
    text = _text(last.content) if last else ""
    if not text:
        msg = "Please type a question about a destination, weather, packing, visas or safety."
        return {"status": "rejected", "final_response": msg,
                "trace": [_event("input_rejected", reason="empty input")]}
    if len(text) > MAX_QUERY_CHARS:
        msg = f"That message is too long (max {MAX_QUERY_CHARS} characters). Please shorten it."
        return {"status": "rejected", "final_response": msg,
                "trace": [_event("input_rejected", reason="input too long")]}
    return {"status": "ok", "iterations": 0, "trace": [_event("input_accepted", query=text)]}


def agent_node(state: AgentState) -> dict:
    messages = [SystemMessage(content=build_system_prompt())] + list(state["messages"])
    start = time.perf_counter()
    try:
        response = _get_llm().invoke(messages)
    except Exception as exc:
        logger.error("llm call failed", extra={"error": str(exc)})
        msg = "I'm having trouble reaching my language model right now. Please try again in a moment."
        return {"status": "error", "final_response": msg,
                "messages": [AIMessage(content=msg)],
                "trace": [_event("llm_error", error=type(exc).__name__, message=str(exc)[:300])]}

    ms = round((time.perf_counter() - start) * 1000)
    calls = response.tool_calls or []
    if calls:
        trace = [_event("agent_decision", decision="call_tools", llm_ms=ms,
                        tools=[c["name"] for c in calls])]
        return {"messages": [response], "trace": trace}

    answer = _text(response.content)
    if not answer:
        answer = "I couldn't produce an answer for that. Could you rephrase your question?"
    return {"messages": [response], "final_response": answer,
            "trace": [_event("agent_decision", decision="final_answer", llm_ms=ms)]}


def tool_node(state: AgentState) -> dict:
    last = state["messages"][-1]
    iterations = state.get("iterations", 0) + 1
    out_messages, trace = [], []
    for call in last.tool_calls:
        name, args = call["name"], dict(call["args"])
        reason = args.get("reason", "")
        tool_args = {k: v for k, v in args.items() if k != "reason"}
        start = time.perf_counter()
        if iterations > MAX_TOOL_ROUNDS:
            result = {"status": "error", "message": "tool call limit reached"}
        elif name not in TOOLS_BY_NAME:
            result = {"status": "error", "message": f"unknown tool '{name}'"}
        else:
            try:
                result = TOOLS_BY_NAME[name].invoke(args)
            except Exception as exc:
                logger.error("tool crashed", extra={"tool": name, "error": str(exc)})
                result = {"status": "error", "message": "tool execution failed"}
        ms = round((time.perf_counter() - start) * 1000)
        status = result.get("status", "unknown") if isinstance(result, dict) else "unknown"
        trace.append(_event("tool_call", tool=name, args=tool_args, reason=reason,
                            status=status, duration_ms=ms,
                            error=result.get("message") if status != "ok" else None))
        out_messages.append(ToolMessage(content=str(result), tool_call_id=call["id"], name=name))
    return {"messages": out_messages, "trace": trace, "iterations": iterations}