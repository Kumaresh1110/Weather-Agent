import json
from pathlib import Path
from types import SimpleNamespace

import lambda_function

CHENNAI = {"name": "Chennai", "country": "India", "latitude": 13.1, "longitude": 80.3}


def call(tool, event):
    custom = {"bedrockAgentCoreToolName": f"Weather___{tool}"}
    context = SimpleNamespace(client_context=SimpleNamespace(custom=custom))
    return lambda_function.lambda_handler(event, context)


def fake_weather_service(monkeypatch, places, answer=None):
    # Replaces the real internet call, so tests are fast and always give the same data.
    def fake_get_json(url, params):
        if url == lambda_function.GEOCODE_URL:
            return {"results": places}
        return answer

    monkeypatch.setattr(lambda_function, "get_json", fake_get_json)


def test_air_quality_returns_the_numbers(monkeypatch):
    fake_weather_service(monkeypatch, [CHENNAI], {"current": {
        "time": "2026-12-23T10:00", "us_aqi": 59, "pm2_5": 13.6, "pm10": 16.5}})

    result = call("get_air_quality", {"city": "Chennai"})

    assert result["place"] == "Chennai, India"
    assert result["us_aqi"] == 59
    assert result["pm2_5"] == 13.6
    assert result["pm10"] == 16.5


def test_unknown_city_returns_and_logs_the_error(monkeypatch, capsys):
    fake_weather_service(monkeypatch, [])

    result = call("get_air_quality", {"city": "Zzzznotacity"})

    assert result == {"error": "No place found for 'Zzzznotacity'"}
    assert '"error": "No place found' in capsys.readouterr().out


def test_unknown_tool_returns_an_error():
    result = call("get_moon_phase", {"city": "Chennai"})

    assert result == {"error": "Unknown tool: get_moon_phase"}


def test_menu_matches_the_code():
    menu = json.loads(Path("tools.json").read_text(encoding="utf-8"))

    assert {tool["name"] for tool in menu} == set(lambda_function.TOOLS)