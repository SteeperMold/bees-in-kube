FROM ghcr.io/astral-sh/uv:bookworm-slim AS base
# Образ Linux с Python, управляемым через uv.

ENV PYTHONUNBUFFERED=1

ENV UV_LINK_MODE=copy

ENV UV_COMPILE_BYTECODE=1

WORKDIR /app


COPY .python-version pyproject.toml uv.lock ./
# .python-version нужен, т.к. используем ghcr.io

RUN uv sync --frozen --no-dev --no-install-project

COPY . .

RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/src"

CMD ["uvicorn", "main:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]


FROM base AS test

# В тестовом образе нужны dev-зависимости: pytest, aiosqlite, ruff.
RUN uv sync --frozen

CMD ["pytest", "-q"]


FROM base AS runtime
