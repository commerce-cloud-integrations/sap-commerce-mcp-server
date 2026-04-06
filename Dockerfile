FROM python:3.13-slim

ENV PATH="/app/.venv/bin:/home/appuser/.local/bin:$PATH"
ENV SAP_BASE_URL=https://host.docker.internal:9002 \
    OCC_SSL_VERIFY=false \
    OCC_DEFAULT_FIELDS=DEFAULT \
    OCC_ACCEPT=application/json \
    OCC_TIMEOUT_SECONDS=30 \
    OCC_RETRY_ATTEMPTS=3 \
    OCC_RETRY_BACKOFF_MAX_SECONDS=10 \
    OCC_API_PATH=/occ/v2 \
    OAUTH_PATH=/authorizationserver/oauth/token \
    ASM_PATH=/assistedservicewebservices \
    DEFAULT_BASE_SITE=apparel-uk \
    DEFAULT_TEST_CUSTOMER=women@hybris.com
ENV OAUTH_CLIENT_ID="" \
    OAUTH_CLIENT_SECRET="" \
    OAUTH_USERNAME="" \
    OAUTH_PASSWORD="" \
    OAUTH_SCOPE=basic

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /bin/bash appuser \
    && curl -LsSf https://astral.sh/uv/install.sh | sh

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./

COPY app ./app
COPY docs/swagger ./docs/swagger

RUN uv sync --frozen --no-dev

USER appuser

CMD ["/app/.venv/bin/python", "-c", "from app.server import mcp; mcp.run(transport='sse', host='0.0.0.0', port=8080)"]
