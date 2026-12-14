#!/usr/bin/env bash
# Shared helpers for Bitbucket Pipelines scripts.
set -euo pipefail

log() {
  printf '[%s] %s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" "$*"
}

require_var() {
  local name="$1"
  if [[ -z "${!name:-}" ]]; then
    log "ERROR: required variable $name is not set."
    exit 1
  fi
}

repo_root() {
  if [[ -n "${BITBUCKET_CLONE_DIR:-}" ]]; then
    printf '%s\n' "$BITBUCKET_CLONE_DIR"
  else
    git rev-parse --show-toplevel
  fi
}
