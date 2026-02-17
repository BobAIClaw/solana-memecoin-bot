#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "${BASE_DIR}"

LOG_DIR="logs"
PID_FILE="${LOG_DIR}/solanabot.pid"
LOG_FILE="${LOG_DIR}/solanabot.log"
mkdir -p "${LOG_DIR}"

if [[ -x "${BASE_DIR}/.venv/bin/python" ]]; then
  PYTHON_BIN="${BASE_DIR}/.venv/bin/python"
else
  PYTHON_BIN="$(command -v python3 || true)"
fi

if [[ -z "${PYTHON_BIN}" ]]; then
  echo "python3 not found"
  exit 1
fi

is_running() {
  local pid="${1:-}"
  if [[ -z "${pid}" ]]; then
    return 1
  fi
  ps -p "${pid}" -o command= 2>/dev/null | grep -q "main.py"
}

if [[ -f "${PID_FILE}" ]]; then
  OLD_PID="$(cat "${PID_FILE}" || true)"
  if is_running "${OLD_PID}"; then
    echo "Solanabot already running (pid=${OLD_PID})"
    exit 0
  fi
  rm -f "${PID_FILE}"
fi

nohup "${PYTHON_BIN}" -u main.py >> "${LOG_FILE}" 2>&1 < /dev/null &
NEW_PID=$!
echo "${NEW_PID}" > "${PID_FILE}"
sleep 2

if is_running "${NEW_PID}"; then
  echo "Solanabot started (pid=${NEW_PID})"
  echo "Log: ${BASE_DIR}/${LOG_FILE}"
else
  echo "Solanabot failed to stay up. Last log lines:"
  tail -n 120 "${LOG_FILE}" || true
  rm -f "${PID_FILE}"
  exit 1
fi
