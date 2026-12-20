"""Integration test: full packing flow. Real graph, real RAG, real weather-tool code;
only the HTTP layer (Open-Meteo) and the LLM are faked."""
from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage, HumanMessage

from app.agent.graph import build_graph
from tests.conftest import tool_call_msg

GEO = {"results": [{"name": "Reykjavik", "country": "Iceland", "latitude": 64.1, "longitude": -21.9}]}
DAILY = {"daily": {"temperature_2m_max": [0.5], "temperature_2m_min": [-3.0], "precipitation_sum": [4.0],
                   "snowfall_sum": [1.0], "wind_speed_10m_max": [30.0]}}


def _resp(payload):
    r = MagicMock()
    r.json.return_value = payload
    r.raise_for_status.return_value = None
    return r


def _fake_get(url, params=None, timeout=None):
    return _resp(GEO if "geocoding" in url else DAILY)


def test_full_packing_flow(use_llm):
    from datetime import date, timedelta
    day = (date.today() + timedelta(days=5)).isoformat()
    llm = use_llm([
        tool_call_msg(
            ("search_destination_guide", {"query": "what to pack for cold wet weather", "city": "Reykjavik", "reason": "guide tips"}),
            ("get_weather_forecast", {"city": "Reykjavik", "date_or_month": day, "reason": "forecast for packing"}),
        ),
        AIMessage(content="From the guide: waterproof layers. Forecast: cold with snow."),
    ])
    with patch("app.weather.weather_tool.requests.get", side_effect=_fake_get):
        state = build_graph().invoke({"messages": [HumanMessage(content="Pack for Reykjavik next week?")], "trace": []})

    calls = [e for e in state["trace"] if e["event"] == "tool_call"]
    assert [c["tool"] for c in calls] == ["search_destination_guide", "get_weather_forecast"]
    assert all(c["status"] == "ok" for c in calls)
    assert state["status"] == "ok" and state["final_response"].startswith("From the guide")

    # The LLM's second turn must have received BOTH real tool results.
    tool_outputs = " ".join(str(m.content) for m in llm.calls[1] if getattr(m, "type", "") == "tool")
    assert "Packing Tips" in tool_outputs and "reykjavik.txt" in tool_outputs   # real RAG output
    assert "forecast" in tool_outputs and "Reykjavik, Iceland" in tool_outputs  # real weather-tool output
    assert [e["event"] for e in state["trace"]][0] == "input_accepted"