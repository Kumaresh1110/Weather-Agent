import os

from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands.tools.mcp import MCPClient

gateway = MCPClient(lambda: aws_iam_streamablehttp_client(
    endpoint=os.environ["GATEWAY_URL"],
    aws_region="us-east-1",
    aws_service="bedrock-agentcore",
))

with gateway:
    print("Tools:", [tool.tool_name for tool in gateway.list_tools_sync()])
    result = gateway.call_tool_sync(
        tool_use_id="test-1",
        name="Weather___get_current_weather",
        arguments={"city": "Chennai"},
    )
    print(result["status"], result["content"])