#!/usr/bin/env bash
set -Eeuo pipefail

# Config
SELENIUM_URL_PRIMARY="http://127.0.0.1:4444/status"
SELENIUM_URL_FALLBACK="http://127.0.0.1:4444/wd/hub/status"
SELENIUM_READY_REGEX='"ready"[[:space:]]*:[[:space:]]*true'
APP_HOST="0.0.0.0"
APP_PORT="${APP_PORT:-80}"     # allow override via env

# Graceful shutdown of children
pids=()
cleanup() {
  echo "[entrypoint] Shutting down..."
  for pid in "${pids[@]:-}"; do
    if kill -0 "$pid" 2>/dev/null; then
      kill -TERM "$pid" || true
    fi
  done
  wait || true
}
trap cleanup SIGINT SIGTERM

echo "[entrypoint] Working dir: $(pwd)"

# Remove stale Chrome lock (can block Chrome startup if user-data-dir is mounted)
rm -f /mnt/user-data-dir/SingletonLock || true

# --- Start Selenium (from the base image) ---
echo "[entrypoint] Starting Selenium..."
/opt/bin/entry_point.sh &
pids+=($!)
SEL_PID=${pids[-1]}

# --- Wait for Selenium readiness ---
echo "[entrypoint] Waiting for Selenium to be ready..."
for i in {1..90}; do
  if curl -fsS "$SELENIUM_URL_PRIMARY" | grep -qE "$SELENIUM_READY_REGEX"; then
    echo "[entrypoint] Selenium ready at $SELENIUM_URL_PRIMARY"
    break
  fi
  # Some image variants still expose the old v3 path
  if curl -fsS "$SELENIUM_URL_FALLBACK" | grep -qE "$SELENIUM_READY_REGEX"; then
    echo "[entrypoint] Selenium ready at $SELENIUM_URL_FALLBACK"
    break
  fi
  sleep 1
  if (( i % 10 == 0 )); then
    echo "[entrypoint] still waiting... ($i s)"
  fi
  # If Selenium process died, fail early
  if ! kill -0 "$SEL_PID" 2>/dev/null; then
    echo "[entrypoint][ERROR] Selenium process exited unexpectedly."
    wait "$SEL_PID" || true
    exit 1
  fi
done

# Final readiness check
if ! curl -fsS "$SELENIUM_URL_PRIMARY" >/dev/null 2>&1 && \
   ! curl -fsS "$SELENIUM_URL_FALLBACK" >/dev/null 2>&1; then
  echo "[entrypoint][ERROR] Selenium did not become ready in time."
  exit 1
fi

# --- Start your web server ---
echo "[entrypoint] Starting Django at ${APP_HOST}:${APP_PORT}"
python3 manage.py runserver "${APP_HOST}:${APP_PORT}" --noreload &
pids+=($!)
APP_PID=${pids[-1]}

# --- Foreground wait: exit when either process exits, then clean up ---
set +e
# wait -n is bash 4.3+, available in Debian/Ubuntu base images
wait -n "${pids[@]}"
status=$?
echo "[entrypoint] A child process exited (status=$status). Stopping the rest..."
cleanup
exit "$status"
