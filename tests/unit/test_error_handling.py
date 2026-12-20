"""Error-handling tests: LLM failure, tool failures, loop guard."""
from langchain_core.messages import AIMessage, HumanMessage

from app.agent import tool_defs
from app.agent.graph import build_graph
from tests.conftest import tool_call_msg


def run(query):
    return build_graph().invoke({"messages": [HumanMessage(content=query)], "trace": []})


def test_llm_failure_returns_friendly_message(use_llm):
    use_llm([RuntimeError("503 service unavailable")])
    state = run("What should I pack for Tokyo?")
    assert state["status"] == "error"
    assert "trouble reaching my language model" in state["final_response"]
    assert any(e["event"] == "llm_error" for e in state["trace"])


def test_weather_api_failure_is_passed_to_llm_not_crash(use_llm, monkeypatch):
    monkeypatch.setattr(tool_defs, "_weather", lambda city, date_or_month: {
        "status": "error", "message": "the weather service timed out"})
    llm = use_llm([
        tool_call_msg(("get_weather_forecast", {"city": "Tokyo", "date_or_month": "March", "reason": "weather"})),
        AIMessage(content="I couldn't get the weather right now, but here is what the guide says."),
    ])
    state = run("Weather in Tokyo in March?")
    call = [e for e in state["trace"] if e["event"] == "tool_call"][0]
    assert call["status"] == "error" and call["error"] == "the weather service timed out"
    assert state["status"] == "ok" and "couldn't get the weather" in state["final_response"]
    assert "timed out" in str(llm.calls[1][-1].content)


def test_tool_exception_is_contained(use_llm, monkeypatch):
    def boom(city, date_or_month):
        raise RuntimeError("unexpected")
    monkeypatch.setattr(tool_defs, "_weather", boom)
    use_llm([
        tool_call_msg(("get_weather_forecast", {"city": "Tokyo", "date_or_month": "March", "reason": "w"})),
        AIMessage(content="Weather is unavailable right now."),
    ])
    state = run("Weather in Tokyo in March?")
    call = [e for e in state["trace"] if e["event"] == "tool_call"][0]
    assert call["status"] == "error"
    assert state["final_response"] == "Weather is unavailable right now."


def test_unknown_tool_name_is_handled(use_llm):
    use_llm([
        tool_call_msg(("book_flight", {"city": "Tokyo", "reason": "x"})),
        AIMessage(content="I cannot book flights."),
    ])
    state = run("Book me a flight")
    call = [e for e in state["trace"] if e["event"] == "tool_call"][0]
    assert call["status"] == "error" and "unknown tool" in call["error"]


def test_endless_tool_loop_is_stopped(use_llm, fake_weather):
    looping = [tool_call_msg(("get_weather_forecast", {"city": "Tokyo", "date_or_month": "March", "reason": "again"}))
               for _ in range(20)]
    use_llm(looping)
    state = run("Weather in Tokyo?")
    n_calls = len([e for e in state["trace"] if e["event"] == "tool_call"])
    assert n_calls <= 6

def test_loop_limit_still_gives_user_a_response(use_llm, fake_weather):
    from app.main import run_query
    use_llm([tool_call_msg(("get_weather_forecast", {"city": "Tokyo", "date_or_month": "March", "reason": "again"}))
             for _ in range(20)])
    result = run_query(build_graph(), "Weather in Tokyo?")
    assert result["response"].strip() != ""
