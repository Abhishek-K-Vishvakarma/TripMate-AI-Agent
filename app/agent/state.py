"""Agent state shared between LangGraph nodes."""
import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    messages: Annotated[list, add_messages]        # conversation incl. tool calls/results
    trace: Annotated[list[dict[str, Any]], operator.add]  # events are appended, never replaced
    status: str                                    # ok | rejected | error
    final_response: str
    iterations: int                                # guards against endless tool loops