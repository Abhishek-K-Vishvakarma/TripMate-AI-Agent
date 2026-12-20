"""Orchestration tests: routing and tool selection with a scripted LLM."""
from langchain_core.messages import AIMessage, HumanMessage

from app.agent.graph import build_graph


def run(query):
    return build_graph().invoke({"messages": [HumanMessage(content=query)], "trace": []})


def tools_used(state):
    return [e["tool"] for e in state["trace"] if e["event"] == "tool_call"]


def test_single_tool_query_uses_only_guide(use_llm, fake_weather):
    from tests.conftest import tool_call_msg
    use_llm([
        tool_call_msg(("search_destination_guide", {"query": "visa and entry requirements", "city": "Tokyo", "reason": "visa question"})),
        AIMessage(content="Tokyo guide, Visa & Entry: visa-free for many nationalities."),
    ])
    state = run("Do I need a visa for Tokyo?")
    assert tools_used(state) == ["search_destination_guide"]
    assert fake_weather == []
    assert state["status"] == "ok" and "visa-free" in state["final_response"]


def test_no_tool_query_skips_tools(use_llm, fake_weather):
    use_llm([AIMessage(content="I can't book flights, but I can help with visas, weather and packing.")])
    state = run("Can you book me a flight to Tokyo?")
    assert tools_used(state) == [] and fake_weather == []
    assert "can't book" in state["final_response"]


def test_ambiguous_query_asks_clarification_without_tools(use_llm):
    use_llm([AIMessage(content="Which destination are you asking about?")])
    state = run("Is it safe?")
    assert tools_used(state) == []
    assert state["status"] == "ok"


def test_multi_tool_packing_chain(use_llm, fake_weather):
    from tests.conftest import tool_call_msg
    use_llm([
        tool_call_msg(
            ("search_destination_guide", {"query": "what to pack", "city": "Reykjavik", "reason": "guide packing tips"}),
            ("get_weather_forecast", {"city": "Reykjavik", "date_or_month": "2026-12-27", "reason": "weather for packing"}),
        ),
        AIMessage(content="Pack waterproof layers (Reykjavik guide, Packing Tips); it will be cold with rain."),
    ])
    state = run("What should I pack for Reykjavik next week?")
    assert tools_used(state) == ["search_destination_guide", "get_weather_forecast"]
    assert fake_weather == [("Reykjavik", "2026-12-27")]
    calls = [e for e in state["trace"] if e["event"] == "tool_call"]
    assert all(c["status"] == "ok" and c["reason"] for c in calls)
    assert "reason" not in calls[0]["args"]


def test_unknown_city_status_reaches_the_llm(use_llm):
    from tests.conftest import tool_call_msg
    llm = use_llm([
        tool_call_msg(("search_destination_guide", {"query": "visa rules", "city": "Paris", "reason": "visa"})),
        AIMessage(content="Paris is not covered by my guides."),
    ])
    state = run("visa for Paris")
    call = [e for e in state["trace"] if e["event"] == "tool_call"][0]
    assert call["status"] == "unknown_destination"
    assert "Paris is not covered" in state["final_response"]
    assert "unknown_destination" in str(llm.calls[1][-1].content)


def test_empty_input_is_rejected_before_llm(use_llm):
    llm = use_llm([AIMessage(content="should never be used")])
    state = run("   ")
    assert state["status"] == "rejected" and llm.calls == []


def test_overlong_input_is_rejected(use_llm):
    llm = use_llm([AIMessage(content="unused")])
    state = run("x" * 1500)
    assert state["status"] == "rejected" and llm.calls == []