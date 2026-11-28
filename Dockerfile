#Construccion y testeo
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

COPY src ./src
COPY tests ./tests
RUN mkdir -p data

RUN --mount=type=secret,id=env_file,target=/app/.env \
    uv run --no-sync python src/pipelines/etl_clima.py && \
    uv run --no-sync python src/pipelines/entrenar.py && \
    uv run --no-sync pytest -v
#-------------------------------------------------------------------------------------------------------
#Produccion
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY src ./src
COPY --from=builder /app/data ./data

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
