"""Tool schemas exposed to the LLM. Each wraps the real tool implementation."""
from langchain_core.tools import tool

from app.tools.destination_tool import search_destination_guide as _search
from app.weather.weather_tool import get_weather_forecast as _weather


@tool
def search_destination_guide(query: str, city: str = "", reason: str = "") -> dict:
    """Search the TripMate destination guides (Bangkok, Barcelona, Reykjavik, Tokyo).

    Use for: visa and entry notes, best time to visit, local customs, packing tips,
    safety and health. Write a descriptive query (e.g. "what to pack for cold, wet
    weather"), not a single word. ALWAYS pass `city` when the user names a destination.
    Returns chunks with their source file. Answer only from the returned chunks.

    Args:
        query: Natural-language question or topic.
        city: Destination city the user asked about (empty if none named).
        reason: One short sentence on why you are calling this tool.
    """
    return _search(query=query, city=city or None)


@tool
def get_weather_forecast(city: str, date_or_month: str, reason: str = "") -> dict:
    """Get weather for a city. Use for weather questions and for packing advice,
    which should reflect real conditions.

    `date_or_month` must be either an ISO date (YYYY-MM-DD) or a month name
    (e.g. "March"). Convert phrases like "next week" or "this Friday" to an ISO date
    using today's date from the system prompt. Dates within ~15 days give a real
    forecast; further dates and months give a clearly labelled historical average.

    Args:
        city: City name.
        date_or_month: ISO date or month name.
        reason: One short sentence on why you are calling this tool.
    """
    return _weather(city=city, date_or_month=date_or_month)


TOOLS = [search_destination_guide, get_weather_forecast]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}