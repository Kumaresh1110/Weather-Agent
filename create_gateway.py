import json
import os
import time

import boto3

ACCOUNT_ID = os.environ["ACCOUNT_ID"]
REGION = "us-east-1"
ROLE_ARN = f"arn:aws:iam::{ACCOUNT_ID}:role/WeatherGatewayRole"
client = boto3.client("bedrock-agentcore-control", region_name=REGION)


def wait_until_ready(get_status):
    while True:
        response = get_status()
        status = response["status"]
        print("  status:", status)
        if status == "READY":
            return response
        if "FAILED" in status or "UNSUCCESSFUL" in status:
            raise SystemExit(f"Stopped: {response.get('statusReasons')}")
        time.sleep(5)


def find_gateway():
    for page in client.get_paginator("list_gateways").paginate():
        for item in page["items"]:
            if item["name"] == "weather-gateway":
                return item["gatewayId"]
    return None


gateway_id = find_gateway()
if gateway_id:
    print("Using the gateway that already exists")
else:
    print("Creating the gateway")
    gateway_id = client.create_gateway(
        name="weather-gateway",
        description="Live weather tools for my agents",
        roleArn=ROLE_ARN,
        protocolType="MCP",
        authorizerType="AWS_IAM",
    )["gatewayId"]
gateway = wait_until_ready(lambda: client.get_gateway(gatewayIdentifier=gateway_id))

if gateway["authorizerType"] != "AWS_IAM" or gateway.get("roleArn") != ROLE_ARN:
    raise SystemExit(
        "This gateway has different settings from the lab:\n"
        f"  sign-in type: {gateway['authorizerType']} (the lab uses AWS_IAM)\n"
        f"  role: {gateway.get('roleArn')} (the lab uses {ROLE_ARN})")

targets = client.list_gateway_targets(gatewayIdentifier=gateway_id)["items"]
target_id = next((t["targetId"] for t in targets if t["name"] == "Weather"), None)
if target_id:
    print("The weather tools are already registered")
else:
    print("Registering the weather tools")
    with open("tools.json", encoding="utf-8") as file:
        tools = json.load(file)
    target_id = client.create_gateway_target(
        gatewayIdentifier=gateway_id,
        name="Weather",
        targetConfiguration={"mcp": {"lambda": {
            "lambdaArn": f"arn:aws:lambda:{REGION}:{ACCOUNT_ID}:function:weather-api",
            "toolSchema": {"inlinePayload": tools},
        }}},
        credentialProviderConfigurations=[{"credentialProviderType": "GATEWAY_IAM_ROLE"}],
    )["targetId"]
wait_until_ready(lambda: client.get_gateway_target(
    gatewayIdentifier=gateway_id, targetId=target_id))

print("\nGATEWAY_ID =", gateway_id)
print("GATEWAY_URL =", gateway["gatewayUrl"])