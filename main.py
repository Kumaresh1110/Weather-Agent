import os

import boto3
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

REGION = "us-east-1"
MODEL_ID = os.environ["MODEL_ID"]
GATEWAY_URL = os.environ["GATEWAY_URL"]
SECRET_NAME = "weather-agent/gemini-api-key"

SYSTEM_PROMPT = (
    "You are a healthy weather assistant. Always use your weather tools for "
    "weather questions and never guess. Give temperatures in Celsius. "
    "If a tool returns an error, say so plainly. "
    "End weather answers with: Weather data by Open-Meteo.com."
)

app = BedrockAgentCoreApp()


def connect_to_gateway():
    # Signs every request with the AWS identity this code runs as.
    return aws_iam_streamablehttp_client(
        endpoint=GATEWAY_URL, aws_region=REGION, aws_service="bedrock-agentcore")

def get_gemini_key():
    # On your PC you can set GEMINI_API_KEY. In AWS the key comes from Secrets Manager.
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        secrets = boto3.client("secretsmanager", region_name=REGION)
        key = secrets.get_secret_value(SecretId=SECRET_NAME)["SecretString"]
    return key.strip()


def choose_model():
    # Gemini models use a Google API key. Everything else goes to Bedrock.
    if MODEL_ID.startswith("gemini"):
        from strands.models.gemini import GeminiModel
        return GeminiModel(
            client_args={"api_key": get_gemini_key()}, model_id=MODEL_ID)
    return BedrockModel(model_id=MODEL_ID, region_name=REGION)


@app.entrypoint
def invoke(payload):
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        return {"error": "'prompt' must be a non-empty string"}
    gateway = MCPClient(connect_to_gateway)
    with gateway:
        agent = Agent(
            model=choose_model(),
            system_prompt=SYSTEM_PROMPT,
            tools=gateway.list_tools_sync(),
        )
        return {"result": str(agent(prompt))}


if __name__ == "__main__":
    app.run()