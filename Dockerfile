# Start from a small Linux image that already has Python 3.13
FROM python:3.13-slim

# Everything below happens in /app inside the image
WORKDIR /app

# Install the packages first, so Docker can reuse this layer when only main.py changes
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev --no-install-project --no-cache

# Add the agent
COPY main.py ./

# Run as a normal user instead of root
RUN useradd --create-home agent
USER agent

# DOCKER_CONTAINER tells AgentCore's library to accept requests from outside the container
ENV DOCKER_CONTAINER=1 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["/app/.venv/bin/python", "main.py"]