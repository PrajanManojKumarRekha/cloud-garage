# The sandbox worker image: takes sandbox commands from Azure Storage, runs them on the Docker engine it is given,
# and serves the results receiver the harnesses report to (python -m app.sandbox.remote).
# Build from backend/diagnosis-service (worker.Dockerfile.dockerignore keeps the context to what the image needs):
#   docker build -f worker.Dockerfile -t garage/sandbox-worker:dev .
# The harness image (harness/Dockerfile) is not part of this one: it must exist on the machine's Docker engine.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY app ./app
RUN python -m pip install --no-cache-dir .

# Runs as root on purpose. The worker is given the host's Docker socket, and whoever can use that socket can already
# start a container that owns the machine, so a non-root user here would add a group id to keep in step with the host
# and no protection against that. The protection is the machine: no inbound access, no keys, an Azure identity that
# reaches only the sandbox storage account, and the cloud metadata address blocked from the sandboxes' networks.
# Never run this image on a machine that holds anything else.
EXPOSE 8090

# The receiver only answers POSTs, so health is whether it accepts a connection.
HEALTHCHECK --interval=15s --timeout=3s --start-period=15s --retries=3 \
    CMD python -c "import os, socket; socket.create_connection(('127.0.0.1', int(os.environ.get('SANDBOX_RECEIVER_PORT', '8090'))), 2).close()"

# Settings are read from the environment at start (see app/sandbox/remote/__main__.py). Exactly one of
# SANDBOX_STORAGE_ACCOUNT_URL (Azure, signed in as the machine's identity) and SANDBOX_STORAGE_CONNECTION_STRING
# (Azurite only) is required. Nothing secret is baked into the image.
CMD ["python", "-m", "app.sandbox.remote"]
