import base64
import json

import boto3

context = {"custom": {"bedrockAgentCoreToolName": "Weather___get_current_weather"}}
response = boto3.client("lambda", region_name="us-east-1").invoke(
    FunctionName="weather-api",
    ClientContext=base64.b64encode(json.dumps(context).encode()).decode(),
    Payload=json.dumps({"city": "Chennai"}),
)
print(json.dumps(json.loads(response["Payload"].read()), indent=2))