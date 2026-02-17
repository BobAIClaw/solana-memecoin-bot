#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "${BASE_DIR}"

PID_FILE="logs/solanabot.pid"

if [[ ! -f "${PID_FILE}" ]]; then
  echo "Solanabot: down (no pid file)"
  exit 0
fi

PID="$(cat "${PID_FILE}" || true)"
if [[ -z "${PID}" ]]; then
  echo "Solanabot: down (empty pid file)"
  exit 0
fi

if ps -p "${PID}" -o command= 2>/dev/null | grep -q "main.py"; then
  echo "Solanabot: running (pid=${PID})"
else
  echo "Solanabot: down (stale pid=${PID})"
fi
