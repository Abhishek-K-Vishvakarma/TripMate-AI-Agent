"""Weather tool backed by Open-Meteo (free, keyless).

get_weather_forecast(city, date_or_month) -> dict
  - near dates (within ~15 days)  -> real forecast
  - far dates / month names       -> multi-year historical average (clearly labelled)
Never raises: failures are returned as {"status": "error" | "not_found" | "invalid_input", ...}.
"""
import calendar
import re
from datetime import date, timedelta
from statistics import mean

import requests

from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger(__name__)

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY_VARS = "temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum,wind_speed_10m_max"
FORECAST_HORIZON_DAYS = 15
HISTORY_YEARS = 3
MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
MONTHS.update({name.lower(): i for i, name in enumerate(calendar.month_abbr) if name})


class _WeatherError(Exception):
    def __init__(self, status: str, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def _get(url: str, params: dict) -> dict:
    try:
        resp = requests.get(url, params=params, timeout=get_settings().weather_timeout)
        resp.raise_for_status()
        return resp.json()
    except requests.Timeout:
        raise _WeatherError("error", "the weather service timed out")
    except requests.RequestException as exc:
        raise _WeatherError("error", f"the weather service is unavailable ({type(exc).__name__})")
    except ValueError:
        raise _WeatherError("error", "the weather service returned an unreadable response")


def _geocode(city: str) -> dict:
    data = _get(GEOCODE_URL, {"name": city, "count": 1, "language": "en", "format": "json"})
    results = data.get("results") or []
    if not results:
        raise _WeatherError("not_found", f"could not find a location named '{city}'")
    r = results[0]
    return {"name": r["name"], "country": r.get("country", ""), "lat": r["latitude"], "lon": r["longitude"]}


def _parse_when(text: str, today: date) -> tuple[str, date | None, int | None]:
    """Return ('date', date, None) or ('month', None, month_number)."""
    text = text.strip().lower()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return "date", date.fromisoformat(text), None
        except ValueError:
            raise _WeatherError("invalid_input", f"'{text}' is not a valid calendar date")
    if text in ("today",):
        return "date", today, None
    if text == "tomorrow":
        return "date", today + timedelta(days=1), None
    if text in MONTHS:
        return "month", None, MONTHS[text]
    raise _WeatherError(
        "invalid_input",
        f"could not understand '{text}'. Use a date like 2026-12-26 or a month name like 'March'.",
    )


def _summarise(tmax: list, tmin: list, precip: list, snow: list, wind: list) -> dict:
    tmax = [v for v in tmax if v is not None]
    tmin = [v for v in tmin if v is not None]
    if not tmax or not tmin:
        raise _WeatherError("error", "weather data was incomplete for that period")
    precip = [v for v in precip if v is not None]
    snow = [v for v in snow if v is not None]
    wind = [v for v in wind if v is not None]
    total_days = len(tmax)
    rainy = sum(1 for v in precip if v >= 1.0)
    snowy = sum(1 for v in snow if v >= 0.5)
    return {
        "temp_range_c": [round(min(tmin)), round(max(tmax))],
        "avg_high_c": round(mean(tmax), 1),
        "avg_low_c": round(mean(tmin), 1),
        "rainy_day_share": round(rainy / total_days, 2) if precip else None,
        "snowy_day_share": round(snowy / total_days, 2) if snow else None,
        "max_wind_kmh": round(max(wind)) if wind else None,
    }


def _describe(s: dict) -> str:
    high, low = s["avg_high_c"], s["avg_low_c"]
    if high >= 30:
        feel = "hot"
    elif high >= 22:
        feel = "warm"
    elif high >= 14:
        feel = "mild"
    elif high >= 5:
        feel = "cool"
    else:
        feel = "cold"
    extras = []
    if (s.get("snowy_day_share") or 0) >= 0.15:
        extras.append("occasional snow")
    if (s.get("rainy_day_share") or 0) >= 0.4:
        extras.append("frequent rain")
    elif (s.get("rainy_day_share") or 0) >= 0.15:
        extras.append("some rain")
    if (s.get("max_wind_kmh") or 0) >= 50:
        extras.append("strong winds")
    return feel + (", " + ", ".join(extras) if extras else "")


def _fetch_daily(url: str, loc: dict, start: date, end: date) -> dict:
    data = _get(url, {
        "latitude": loc["lat"], "longitude": loc["lon"],
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "daily": DAILY_VARS, "timezone": "auto",
    })
    daily = data.get("daily") or {}
    return _summarise(
        daily.get("temperature_2m_max", []), daily.get("temperature_2m_min", []),
        daily.get("precipitation_sum", []), daily.get("snowfall_sum", []),
        daily.get("wind_speed_10m_max", []),
    )


def get_weather_forecast(city: str, date_or_month: str, today: date | None = None) -> dict:
    """Look up weather for a city on a date (YYYY-MM-DD) or in a month (e.g. 'March')."""
    today = today or date.today()
    request = {"city": city, "date_or_month": date_or_month}
    try:
        if not isinstance(city, str) or not city.strip():
            raise _WeatherError("invalid_input", "city must be a non-empty string")
        if not isinstance(date_or_month, str) or not date_or_month.strip():
            raise _WeatherError("invalid_input", "date_or_month must be a non-empty string")

        kind, day, month = _parse_when(date_or_month, today)
        loc = _geocode(city.strip())
        place = f"{loc['name']}, {loc['country']}".strip(", ")

        if kind == "date":
            if day < today:
                raise _WeatherError("invalid_input", f"{day.isoformat()} is in the past")
            if day <= today + timedelta(days=FORECAST_HORIZON_DAYS):
                summary = _fetch_daily(FORECAST_URL, loc, day, day)
                data_type, period = "forecast", day.isoformat()
                note = "Real forecast from Open-Meteo for this date."
            else:
                # Too far for a forecast: average the same calendar week over past years.
                summaries = []
                for back in range(1, HISTORY_YEARS + 1):
                    try:
                        center = day.replace(year=day.year - back)
                    except ValueError:  # 29 Feb
                        center = day.replace(year=day.year - back, day=28)
                    summaries.append(_fetch_daily(ARCHIVE_URL, loc, center - timedelta(days=3), center + timedelta(days=3)))
                summary = _combine(summaries)
                data_type, period = "historical_average", day.isoformat()
                note = ("Not a forecast: that date is too far ahead. This is the typical weather around "
                        f"that time of year, averaged over the past {HISTORY_YEARS} years.")
        else:
            summaries = []
            for back in range(1, HISTORY_YEARS + 1):
                year = today.year - back
                last = calendar.monthrange(year, month)[1]
                summaries.append(_fetch_daily(ARCHIVE_URL, loc, date(year, month, 1), date(year, month, last)))
            summary = _combine(summaries)
            data_type, period = "historical_average", calendar.month_name[month]
            note = ("Not a forecast: this is the typical weather for that month, "
                    f"averaged over the past {HISTORY_YEARS} years.")

        result = {
            "status": "ok", "city": place, "period": period, "data_type": data_type,
            "conditions": _describe(summary), "note": note, **summary,
        }
        logger.info("weather ok", extra={"tool": "get_weather_forecast", "tool_args": request, "data_type": data_type})
        return result
    except _WeatherError as exc:
        logger.warning("weather failed", extra={"tool": "get_weather_forecast", "tool_args": request, "status": exc.status, "error": exc.message})
        return {"status": exc.status, "message": exc.message, "city": city, "period": date_or_month}
    except Exception as exc:  # last-resort guard: a tool must never crash the agent
        logger.error("weather unexpected error", extra={"tool": "get_weather_forecast", "tool_args": request, "error": str(exc)})
        return {"status": "error", "message": "unexpected weather lookup failure", "city": city, "period": date_or_month}


def _combine(summaries: list[dict]) -> dict:
    def avg(key):
        vals = [s[key] for s in summaries if s.get(key) is not None]
        return round(mean(vals), 2) if vals else None
    return {
        "temp_range_c": [min(s["temp_range_c"][0] for s in summaries), max(s["temp_range_c"][1] for s in summaries)],
        "avg_high_c": round(mean(s["avg_high_c"] for s in summaries), 1),
        "avg_low_c": round(mean(s["avg_low_c"] for s in summaries), 1),
        "rainy_day_share": avg("rainy_day_share"),
        "snowy_day_share": avg("snowy_day_share"),
        "max_wind_kmh": max((s["max_wind_kmh"] for s in summaries if s.get("max_wind_kmh") is not None), default=None),
    }