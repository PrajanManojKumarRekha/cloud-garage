FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY app ./app
RUN python -m pip install --no-cache-dir . \
    && groupadd --gid 10001 diagnosis \
    && useradd --uid 10001 --gid diagnosis --no-create-home diagnosis

USER diagnosis

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2).close()"

# Credentials are passed at runtime via environment variables, never baked into the image.
# Required: DIAGNOSIS_GEMINI_API_KEY, DIAGNOSIS_OPENAI_API_KEY (non-empty, service fails at startup if missing).
# Optional: DIAGNOSIS_GEMINI_MODEL, DIAGNOSIS_OPENAI_MODEL, DIAGNOSIS_ENVIRONMENT, DIAGNOSIS_APP_NAME.
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
