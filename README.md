# Weather Agent on AWS
I built and deployed a weather decision agent on Amazon Bedrock AgentCore. It runs as a Docker container on AgentCore Runtime, uses an Amazon Nova model, and reaches its tools through AgentCore Gateway and AWS Lambda. Fixed rules, not the AI, decide whether outdoor work can go ahead. It supports several industries, and keeps each customer's sites separate even if a question claims to be from someone else.

## How it works

```mermaid
flowchart LR
    You --> Agent["Strands agent<br/>(Docker container)"]
    Agent --> Model["Gemini or Amazon Bedrock"]
    Agent -->|MCP| Gateway["AgentCore Gateway"]
    Gateway --> Lambda["AWS Lambda"]
    Lambda --> API["Open-Meteo API"]
```

The model decides which tool to use. The Gateway offers the Lambda function's tools to the agent through MCP.

## Tools

| Tool | What it does |
|---|---|
| `get_current_weather` | Live weather for a city |
| `get_forecast` | Forecast for the next 1 to 7 days |
| `get_air_quality` | US AQI, PM2.5 and PM10 |

## Built with

Python, Strands Agents, Amazon Bedrock AgentCore Gateway, AWS Lambda, IAM, Secrets Manager, Docker, Amazon ECR and CloudWatch

## Security

- The Gemini API key is kept in AWS Secrets Manager, not in the code or the Docker image.
- The agent signs its Gateway requests with AWS credentials (SigV4).
- The container runs as a normal user, not root.

## Run it on your PC

You need the Lambda function and Gateway in your own AWS account first.

1. Copy `settings.example.cmd` to `settings.cmd` and fill in your values.
2. Run `settings.cmd`, then `uv sync`.
3. Run `uv run python main.py`.
4. Send a question to `http://localhost:8080/invocations`.

## Status

The agent works on my PC with the live Gateway and Lambda. The Docker image is in Amazon ECR. Deployment to AgentCore Runtime is waiting for an AWS account limit to be raised.

## What I learned

- **AI agents:** I built an agent with Strands that chooses the right tool for each question and answers with live data.
- **MCP and AgentCore Gateway:** I wrote my own air quality tool and added it through the Gateway. The agent could use it without any change to its own code.
- **AWS Lambda:** I wrote and deployed a weather function. When I found that its logs didn't show why a call failed, I added error logging and confirmed it in CloudWatch.
- **Docker:** I packaged the agent as an ARM64 image and pushed it to Amazon ECR. I learned to install packages before copying the code, so small code changes don't reinstall everything.
- **AWS security:** I use an administrator sign-in instead of the root user, give the agent its own IAM role, and keep the API key in Secrets Manager.
