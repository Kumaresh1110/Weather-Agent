import json
import urllib.error
import urllib.parse
import urllib.request

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

WEATHER_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "freezing fog",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    56: "light freezing drizzle", 57: "freezing drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    66: "light freezing rain", 67: "freezing rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains",
    80: "light showers", 81: "showers", 82: "violent showers",
    85: "light snow showers", 86: "heavy snow showers",
    95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with heavy hail",
}


def get_json(url, params):
    full_url = url + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(full_url, timeout=8) as response:
        return json.load(response)


def find_place(city):
    data = get_json(GEOCODE_URL, {"name": city, "count": 1, "language": "en"})
    places = data.get("results")
    if not places:
        raise ValueError(f"No place found for '{city}'")
    return places[0]


def place_name(place):
    parts = [place["name"], place.get("admin1"), place.get("country")]
    return ", ".join(p for p in parts if p)


def current_weather(event):
    place = find_place(event["city"])
    data = get_json(FORECAST_URL, {
        "latitude": place["latitude"], "longitude": place["longitude"],
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
                   "precipitation,weather_code,wind_speed_10m",
        "timezone": "auto",
    })
    now = data["current"]
    return {
        "place": place_name(place),
        "local_time": now["time"],
        "conditions": WEATHER_CODES.get(now["weather_code"], "unknown"),
        "temperature_c": now["temperature_2m"],
        "feels_like_c": now["apparent_temperature"],
        "humidity_percent": now["relative_humidity_2m"],
        "precipitation_mm": now["precipitation"],
        "wind_kmh": now["wind_speed_10m"],
        "source": "Open-Meteo.com",
    }


def forecast(event):
    days = max(1, min(int(event.get("days", 3)), 7))
    place = find_place(event["city"])
    data = get_json(FORECAST_URL, {
        "latitude": place["latitude"], "longitude": place["longitude"],
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                 "precipitation_probability_max",
        "forecast_days": days,
        "timezone": "auto",
    })
    d = data["daily"]
    return {
        "place": place_name(place),
        "days": [
            {
                "date": d["time"][i],
                "conditions": WEATHER_CODES.get(d["weather_code"][i], "unknown"),
                "high_c": d["temperature_2m_max"][i],
                "low_c": d["temperature_2m_min"][i],
                "rain_chance_percent": d["precipitation_probability_max"][i],
            }
            for i in range(len(d["time"]))
        ],
        "source": "Open-Meteo.com",
    }

def air_quality(event):
    place = find_place(event["city"])
    data = get_json(AIR_QUALITY_URL, {
        "latitude": place["latitude"], "longitude": place["longitude"],
        "current": "us_aqi,pm2_5,pm10",
        "timezone": "auto",
    })
    now = data["current"]
    return {
        "place": place_name(place),
        "local_time": now["time"],
        "us_aqi": now["us_aqi"],
        "pm2_5": now["pm2_5"],
        "pm10": now["pm10"],
        "source": "Open-Meteo.com",
    }

TOOLS = {
    "get_current_weather": current_weather,
    "get_forecast": forecast,
    "get_air_quality": air_quality,
}


def lambda_handler(event, context):
    # The Gateway sends the tool name as "<target name>___<tool name>".
    full_name = context.client_context.custom["bedrockAgentCoreToolName"]
    tool = full_name.split("___", 1)[-1]
    print(json.dumps({"tool": tool, "input": event}))
    if tool not in TOOLS:
        return {"error": f"Unknown tool: {tool}"}
    try:
        return TOOLS[tool](event)
    except (ValueError, KeyError) as error:
        print(json.dumps({"tool": tool, "error": str(error)}))
        return {"error": str(error)}
    except urllib.error.URLError as error:
        print(json.dumps({"tool": tool, "error": str(error)}))
        return {"error": f"Weather service problem: {error}"}