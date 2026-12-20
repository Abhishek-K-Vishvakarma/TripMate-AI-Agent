"""Unit tests for the weather tool (Open-Meteo mocked)."""
from datetime import date
from unittest.mock import MagicMock, patch

import requests

from app.weather import weather_tool as wt

TODAY = date(2026, 12, 20)
GEO = {"results": [{"name": "Tokyo", "country": "Japan", "latitude": 35.7, "longitude": 139.7}]}


def _daily(days=1, tmax=10.0, tmin=2.0):
    return {"daily": {
        "temperature_2m_max": [tmax] * days, "temperature_2m_min": [tmin] * days,
        "precipitation_sum": [0.0] * days, "snowfall_sum": [0.0] * days,
        "wind_speed_10m_max": [15.0] * days,
    }}


def _resp(payload):
    r = MagicMock()
    r.json.return_value = payload
    r.raise_for_status.return_value = None
    return r


def _fake_get(url, params=None, timeout=None):
    if "geocoding" in url:
        return _resp(GEO)
    if "archive" in url:
        return _resp(_daily(days=31))
    return _resp(_daily())


def test_near_date_returns_forecast():
    with patch("app.weather.weather_tool.requests.get", side_effect=_fake_get):
        r = wt.get_weather_forecast("Tokyo", "2026-12-25", today=TODAY)
    assert r["status"] == "ok" and r["data_type"] == "forecast"
    assert r["temp_range_c"] == [2, 10]


def test_month_returns_labelled_historical_average():
    with patch("app.weather.weather_tool.requests.get", side_effect=_fake_get):
        r = wt.get_weather_forecast("Tokyo", "March", today=TODAY)
    assert r["status"] == "ok" and r["data_type"] == "historical_average"
    assert "Not a forecast" in r["note"]


def test_far_date_is_historical_not_forecast():
    with patch("app.weather.weather_tool.requests.get", side_effect=_fake_get):
        r = wt.get_weather_forecast("Tokyo", "2027-07-10", today=TODAY)
    assert r["data_type"] == "historical_average"


def test_unknown_city():
    with patch("app.weather.weather_tool.requests.get", return_value=_resp({})):
        r = wt.get_weather_forecast("Xyzzyville", "March", today=TODAY)
    assert r["status"] == "not_found"


def test_invalid_inputs():
    assert wt.get_weather_forecast("", "March", today=TODAY)["status"] == "invalid_input"
    assert wt.get_weather_forecast("Tokyo", "sometime soon", today=TODAY)["status"] == "invalid_input"
    assert wt.get_weather_forecast("Tokyo", "2020-01-01", today=TODAY)["status"] == "invalid_input"


def test_timeout_returns_error_not_exception():
    with patch("app.weather.weather_tool.requests.get", side_effect=requests.Timeout()):
        r = wt.get_weather_forecast("Tokyo", "March", today=TODAY)
    assert r["status"] == "error" and "timed out" in r["message"]


def test_incomplete_data_returns_error():
    def get(url, params=None, timeout=None):
        return _resp(GEO if "geocoding" in url else {"daily": {}})
    with patch("app.weather.weather_tool.requests.get", side_effect=get):
        r = wt.get_weather_forecast("Tokyo", "2026-12-25", today=TODAY)
    assert r["status"] == "error"