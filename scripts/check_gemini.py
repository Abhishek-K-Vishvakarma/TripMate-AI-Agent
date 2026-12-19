"""One-off check: does Gemini respond, and does it do tool calling?"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import get_settings

s = get_settings()
print("model:", s.gemini_model, "| key set:", bool(s.google_api_key))
llm = ChatGoogleGenerativeAI(model=s.gemini_model, google_api_key=s.google_api_key, temperature=0)

print("\n--- 1. plain call ---")
print(llm.invoke("Reply with exactly one word: pong").content)


@tool
def get_weather_forecast(city: str, date_or_month: str) -> dict:
    """Get weather for a city on a date (YYYY-MM-DD) or in a month name."""
    return {}


print("\n--- 2. tool calling ---")
resp = llm.bind_tools([get_weather_forecast]).invoke("What is the weather in Tokyo in March?")
print("tool_calls:", resp.tool_calls)