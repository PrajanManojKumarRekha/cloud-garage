#!/usr/bin/env bash
# CI tasks for backend/diagnosis-service (Python 3.13).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

usage() {
  cat <<'EOF'
Usage: diagnosis-service-ci.sh <test|lint|build>

lint runs bytecode compilation on app/ and tests/ (no project linter is configured yet).
EOF
}

if [[ $# -ne 1 ]]; then
  usage
  exit 1
fi

TASK="$1"
ROOT="$(repo_root)"
SERVICE="$ROOT/backend/diagnosis-service"

cd "$SERVICE"

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip

case "$TASK" in
  test)
    python -m pip install -e '.[test]'
    python -m pytest
    ;;
  lint)
    python -m pip install -e .
    python -m compileall -q app tests
    ;;
  build)
    python -m pip install -e .
    python -m pip wheel --no-deps -w dist .
    ;;
  *)
    log "ERROR: unknown task '$TASK'"
    usage
    exit 1
    ;;
esac
