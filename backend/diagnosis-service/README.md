# Diagnosis Service

Python 3.13 and FastAPI service skeleton. Verified with Python 3.13.1.

## Local setup

From the repository root:

```sh
cd backend/diagnosis-service
python3.13 --version
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Use Python 3.13.1 or a later 3.13 patch release. Python 3.14 is not supported yet.
`.python-version` records 3.13.1 as the development version for compatible tools;
it does not install or select Python by itself. The project's `requires-python`
setting permits `>=3.13.1,<3.14`. Only 3.13.1 has been verified so far.

The virtual environment (`.venv`) keeps this service's installed libraries separate
from other projects. The `-e` option installs the project in editable mode, so
changes to application files are available without reinstalling the project.
Dependencies are declared in `pyproject.toml`; their version ranges are not a
complete dependency lock.

## Run locally

With the virtual environment active, from this service directory:

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/docs> for FastAPI's generated API documentation.
Port 8000 is a local development example, not a deployment contract.
Stop the server with Ctrl+C. Run `deactivate` to leave the virtual environment.

## Current scope

This skeleton starts an empty app. Health checks, environment configuration,
the async LLM interface and mock, and their tests follow in later SCRUM-89 changes.
There are no diagnosis endpoints yet; requesting `/` returns 404.
Docker and gateway integration belong to SCRUM-104.
