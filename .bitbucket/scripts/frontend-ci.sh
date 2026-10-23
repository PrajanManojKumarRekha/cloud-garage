#!/usr/bin/env bash
# CI tasks for frontend/garage-web.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

usage() {
  cat <<'EOF'
Usage: frontend-ci.sh <test|lint|build>
EOF
}

if [[ $# -ne 1 ]]; then
  usage
  exit 1
fi

TASK="$1"
ROOT="$(repo_root)"
WEB="$ROOT/frontend/garage-web"

cd "$WEB"

case "$TASK" in
  test)
    npm ci
    CI=true npm test -- --watch=false
    ;;
  lint)
    npm ci
    npx prettier --check .
    ;;
  build)
    npm ci
    # dev-local serve profile uses the development build configuration.
    npx ng build --configuration development
    ;;
  *)
    log "ERROR: unknown task '$TASK'"
    usage
    exit 1
    ;;
esac
