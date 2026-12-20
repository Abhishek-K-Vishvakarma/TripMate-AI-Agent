"""Shared fixtures: fake LLM, temp vector store, mocked weather."""
import pytest
from langchain_core.messages import AIMessage

from app.agent import nodes, tool_defs
from app.config import Settings, get_settings
from app.rag import ingestion, retriever


class FakeLLM:
    """Returns scripted AIMessages in order, and records what it was sent."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = []

    def invoke(self, messages):
        self.calls.append(messages)
        if not self.script:
            return AIMessage(content="(no more scripted responses)")
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def tool_call_msg(*calls):
    return AIMessage(
        content="",
        tool_calls=[{"name": n, "args": a, "id": f"call_{i}", "type": "tool_call"} for i, (n, a) in enumerate(calls)],
    )


@pytest.fixture(autouse=True)
def temp_vectorstore(tmp_path, monkeypatch):
    base = get_settings()
    patched = Settings(
        google_api_key="test", gemini_model=base.gemini_model, embedding_model=base.embedding_model,
        log_level="INFO", weather_timeout=5, data_dir=base.data_dir,
        vectorstore_dir=tmp_path / "vs", logs_dir=tmp_path / "logs",
    )
    monkeypatch.setattr(retriever, "get_settings", lambda: patched)
    monkeypatch.setattr(ingestion, "get_settings", lambda: patched)


@pytest.fixture
def fake_weather(monkeypatch):
    calls = []

    def fake(city, date_or_month):
        calls.append((city, date_or_month))
        return {"status": "ok", "city": f"{city}", "period": date_or_month, "data_type": "forecast",
                "conditions": "cold, frequent rain", "avg_high_c": 0.5, "avg_low_c": -3.0}

    monkeypatch.setattr(tool_defs, "_weather", fake)
    return calls


@pytest.fixture
def use_llm(monkeypatch):
    def _use(script):
        llm = FakeLLM(script)
        monkeypatch.setattr(nodes, "_get_llm", lambda: llm)
        return llm
    return _use