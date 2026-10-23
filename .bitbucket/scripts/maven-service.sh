#!/usr/bin/env bash
# Run Maven goals for a Garage Java service under backend/<name>.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

usage() {
  cat <<'EOF'
Usage: maven-service.sh <service-dir-relative-to-backend> <goal> [extra mvn args...]

Goals:
  test   Unit/integration tests with SPRING_PROFILES_ACTIVE=dev-local
  lint   spotless:check and checkstyle:check
  build  Package without running tests

Environment (optional):
  MAVEN_REDIS_HOST   When set, exports SPRING_DATA_REDIS_HOST for tests
EOF
}

if [[ $# -lt 2 ]]; then
  usage
  exit 1
fi

SERVICE="$1"
GOAL="$2"
shift 2

ROOT="$(repo_root)"
SERVICE_DIR="$ROOT/backend/$SERVICE"

if [[ ! -f "$SERVICE_DIR/pom.xml" ]]; then
  log "ERROR: missing pom.xml at backend/$SERVICE"
  exit 1
fi

cd "$SERVICE_DIR"
chmod +x mvnw

export SPRING_PROFILES_ACTIVE=dev-local

if [[ -n "${DOCKER_HOST:-}" ]]; then
  export TESTCONTAINERS_RYUK_DISABLED=true
fi

MVN_ARGS=(-B)
case "$GOAL" in
  test)
    if [[ -n "${MAVEN_REDIS_HOST:-}" ]]; then
      export SPRING_DATA_REDIS_HOST="$MAVEN_REDIS_HOST"
    fi
    MVN_ARGS+=(-Dspotless.check.skip=true -Dcheckstyle.skip=true test)
    if grep -q 'maven-failsafe-plugin' pom.xml; then
      MVN_ARGS+=(failsafe:integration-test failsafe:verify)
    fi
    ;;
  lint)
    MVN_ARGS+=(spotless:check checkstyle:check)
    ;;
  build)
    MVN_ARGS+=(-DskipTests package)
    ;;
  *)
    log "ERROR: unknown goal '$GOAL'"
    usage
    exit 1
    ;;
esac

if [[ $# -gt 0 ]]; then
  MVN_ARGS+=("$@")
fi

log "backend/$SERVICE: mvn ${MVN_ARGS[*]}"
./mvnw "${MVN_ARGS[@]}"
