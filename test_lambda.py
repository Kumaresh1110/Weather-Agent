import json
from types import SimpleNamespace

from lambda_function import lambda_handler


def call(tool, event):
    custom = {"bedrockAgentCoreToolName": f"Weather___{tool}"}
    context = SimpleNamespace(client_context=SimpleNamespace(custom=custom))
    print(tool, json.dumps(lambda_handler(event, context), indent=2))


call("get_current_weather", {"city": "Chennai"})
call("get_forecast", {"city": "London, United Kingdom", "days": 2})
call("get_current_weather", {"city": "Zzzznotacity"})
call("get_air_quality", {"city": "New York"})