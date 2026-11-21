FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# The build context is the repository root, because the shared contracts/ folder lives there:
#   docker build -f backend/diagnosis-service/Dockerfile -t garage/diagnosis-service:dev .
COPY backend/diagnosis-service/pyproject.toml backend/diagnosis-service/README.md ./
COPY backend/diagnosis-service/app ./app
RUN python -m pip install --no-cache-dir . \
    && groupadd --gid 10001 diagnosis \
    && useradd --uid 10001 --gid diagnosis --no-create-home diagnosis

# Schemas the service validates against, and the database migrations (run with `python -m alembic upgrade head`).
COPY contracts ./contracts
COPY backend/diagnosis-service/alembic.ini ./alembic.ini
COPY backend/diagnosis-service/migrations ./migrations
ENV DIAGNOSIS_CONTRACTS_DIR=/app/contracts

USER diagnosis

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2).close()"

# Credentials are passed at runtime via environment variables, never baked into the image.
# Required: DIAGNOSIS_GEMINI_API_KEY, DIAGNOSIS_OPENAI_API_KEY (non-empty, service fails at startup if missing).
# Optional: DIAGNOSIS_GEMINI_MODEL, DIAGNOSIS_OPENAI_MODEL, DIAGNOSIS_ENVIRONMENT, DIAGNOSIS_APP_NAME.
# Needed for diagnoses: DIAGNOSIS_DATABASE_URL (PostgreSQL) and PROJECT_SERVICE_URI (default http://project-service:8080).
# Needed for repository code: REPOSITORY_SERVICE_URI (default http://repository-integration-service:8080)
# and INTERNAL_API_SECRET (the same value on the Repository Integration Service).
# Optional Service Bus: use DIAGNOSIS_SERVICE_BUS_CONNECTION_STRING only in dev-local, or
# DIAGNOSIS_SERVICE_BUS_NAMESPACE with managed identity; queue, concurrency and lock renewal are configurable.
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
