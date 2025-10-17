FROM python:3.13-slim

ENV PATH="/root/.local/bin:$PATH"

RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

RUN curl -LsSf https://astral.sh/uv/install.sh | sh -s -- -y

WORKDIR /app

COPY pyproject.toml uv.lock ./ 

RUN uv sync --frozen --no-dev

COPY . .

CMD ["fastmcp", "serve", "app/server.py", "--sse", ":8080"]
