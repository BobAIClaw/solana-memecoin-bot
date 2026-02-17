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
  rm -f "${PID_FILE}"
  echo "Solanabot: cleaned empty pid file"
  exit 0
fi

if kill -0 "${PID}" 2>/dev/null; then
  kill "${PID}" || true
  sleep 1
  if kill -0 "${PID}" 2>/dev/null; then
    kill -9 "${PID}" || true
  fi
  echo "Solanabot stopped pid=${PID}"
else
  echo "Solanabot: stale pid file cleaned (${PID})"
fi

rm -f "${PID_FILE}"
