FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

# Deps de sistema: libpq para psycopg2, gcc para compilar, curl para healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        curl \
        postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install -r requirements.txt

# Código + seeds (fallback para rodar a imagem sem compose)
COPY pipeline/ ./pipeline/
COPY api/ ./api/
COPY seeds/ ./seeds/

# Usuário não-root
RUN useradd -m --uid 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# Default: sobe a API. Bootstrap/ingest sobrescrevem no compose.
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]