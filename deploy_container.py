import os
import sys
import time

import boto3

ACCOUNT_ID = os.environ["ACCOUNT_ID"]
REGION = "us-east-1"
NAME = "weather_agent"
TAG = sys.argv[1] if len(sys.argv) > 1 else "v1"
IMAGE = f"{ACCOUNT_ID}.dkr.ecr.{REGION}.amazonaws.com/weather-agent:{TAG}"

client = boto3.client("bedrock-agentcore-control", region_name=REGION)

settings = dict(
    agentRuntimeArtifact={"containerConfiguration": {"containerUri": IMAGE}},
    roleArn=f"arn:aws:iam::{ACCOUNT_ID}:role/WeatherAgentRuntimeRole",
    networkConfiguration={"networkMode": "PUBLIC"},
    environmentVariables={
        "MODEL_ID": os.environ["MODEL_ID"],
        "GATEWAY_URL": os.environ["GATEWAY_URL"],
    },
    lifecycleConfiguration={"idleRuntimeSessionTimeout": 300, "maxLifetime": 1800},
)

existing = None
for page in client.get_paginator("list_agent_runtimes").paginate():
    for runtime in page["agentRuntimes"]:
        if runtime["agentRuntimeName"] == NAME:
            existing = runtime["agentRuntimeId"]

print("Deploying", IMAGE)
if existing:
    print("Updating the existing runtime")
    runtime = client.update_agent_runtime(
        agentRuntimeId=existing,
        metadataConfiguration={"requireMMDSV2": True},
        **settings,
    )
else:
    print("Creating the runtime")
    runtime = client.create_agent_runtime(agentRuntimeName=NAME, **settings)

while True:
    details = client.get_agent_runtime(agentRuntimeId=runtime["agentRuntimeId"])
    print("  status:", details["status"])
    if details["status"] == "READY":
        break
    if "FAILED" in details["status"]:
        raise SystemExit(details.get("failureReason", "Deployment failed"))
    time.sleep(5)

print("\nRUNTIME_ARN =", details["agentRuntimeArn"])