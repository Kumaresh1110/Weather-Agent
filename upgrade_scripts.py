import io
import json
import os
import time
import zipfile

import boto3

ACCOUNT_ID = os.environ["ACCOUNT_ID"]
REGION = "us-east-1"
lambda_client = boto3.client("lambda", region_name=REGION)
gateway_client = boto3.client("bedrock-agentcore-control", region_name=REGION)

with open("tools.json", encoding="utf-8") as file:
    tools = json.load(file)

print("Updating the Lambda code")
buffer = io.BytesIO()
with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
    info = zipfile.ZipInfo("lambda_function.py", date_time=(2026, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    with open("lambda_function.py", "rb") as file:
        archive.writestr(info, file.read())
lambda_client.update_function_code(FunctionName="weather-api", ZipFile=buffer.getvalue())
lambda_client.get_waiter("function_updated_v2").wait(FunctionName="weather-api")
print("  done")

gateway_id = None
for page in gateway_client.get_paginator("list_gateways").paginate():
    for item in page["items"]:
        if item["name"] == "weather-gateway":
            gateway_id = item["gatewayId"]
if not gateway_id:
    raise SystemExit("Could not find weather-gateway")

targets = gateway_client.list_gateway_targets(gatewayIdentifier=gateway_id)["items"]
target_id = next((t["targetId"] for t in targets if t["name"] == "Weather"), None)
if not target_id:
    raise SystemExit("Could not find the Weather target")

print("Updating the Gateway tools:", ", ".join(tool["name"] for tool in tools))
gateway_client.update_gateway_target(
    gatewayIdentifier=gateway_id,
    targetId=target_id,
    name="Weather",
    targetConfiguration={"mcp": {"lambda": {
        "lambdaArn": f"arn:aws:lambda:{REGION}:{ACCOUNT_ID}:function:weather-api",
        "toolSchema": {"inlinePayload": tools},
    }}},
    credentialProviderConfigurations=[{"credentialProviderType": "GATEWAY_IAM_ROLE"}],
)
while True:
    target = gateway_client.get_gateway_target(
        gatewayIdentifier=gateway_id, targetId=target_id)
    print("  status:", target["status"])
    if target["status"] == "READY":
        break
    if "FAILED" in target["status"] or "UNSUCCESSFUL" in target["status"]:
        raise SystemExit(f"Stopped: {target.get('statusReasons')}")
    time.sleep(5)