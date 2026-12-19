#!/bin/bash
set -euo pipefail

# Switches between the existing Splash-M1/Qwen4 service and the isolated
# Muse Glimmer 1.5 service. It never edits an Agent's provider/default model.

ACTION="${1:-status}"
UID_NUM="$(id -u)"
DOMAIN="gui/${UID_NUM}"
SPLASH_LABEL="com.iamcheyan.splash-qwen4-q6"
SPLASH_PLIST="${HOME}/Library/LaunchAgents/${SPLASH_LABEL}.plist"
MUSE_LABEL="com.iamcheyan.muse-glimmer-1-5"
MUSE_PLIST="${HOME}/Library/LaunchAgents/${MUSE_LABEL}.plist"
MUSE_HOME="${MUSE_HOME:-${HOME}/Applications/muse-glimmer-1.5}"
MUSE_BIN="${MUSE_HOME}/venv/bin/muse-inference"
LOG_DIR="${HOME}/Library/Logs"

usage() {
  cat <<'EOF'
Usage: switch-local-model.sh {splash|muse|status}

  splash  Stop Muse Glimmer, then start Splash-M1/Qwen4 on port 8002.
  muse    Stop Splash-M1, then start Muse Glimmer 1.5 on port 8004.
  status  Show which local endpoints are responding.

This only switches inference services. It does not change Pi/Agent model settings.
EOF
}

job_loaded() {
  launchctl print "${DOMAIN}/$1" >/dev/null 2>&1
}

http_status() {
  curl --silent --output /dev/null --max-time 2 --connect-timeout 1 \
    --write-out '%{http_code}' "http://127.0.0.1:$1/v1/models" 2>/dev/null || true
}

endpoint_ready() {
  local code
  code="$(http_status "$1")"
  [[ "$code" == 2* ]]
}

wait_endpoint_down() {
  local port="$1" code i
  for i in {1..30}; do
    code="$(http_status "$port")"
    [[ "$code" == "000" || -z "$code" ]] && return 0
    sleep 1
  done
  return 1
}

wait_endpoint_ready() {
  local port="$1" i
  for i in {1..240}; do
    endpoint_ready "$port" && return 0
    sleep 1
  done
  return 1
}

stop_job() {
  local label="$1" plist="$2" port="$3"
  if job_loaded "$label"; then
    launchctl bootout "${DOMAIN}/${label}"
  fi
  if ! wait_endpoint_down "$port"; then
    echo "Port ${port} is still answering after stopping ${label}." >&2
    echo "No other engine was started, to avoid running both models together." >&2
    return 1
  fi
}

make_muse_plist() {
  [[ -x "$MUSE_BIN" ]] || {
    echo "Muse is not installed at ${MUSE_HOME}." >&2
    return 1
  }
  mkdir -p "$(dirname "$MUSE_PLIST")" "$LOG_DIR"
  if [[ ! -f "$MUSE_PLIST" ]]; then
    cat > "$MUSE_PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>${MUSE_LABEL}</string>
  <key>ProgramArguments</key>
  <array>
    <string>${MUSE_BIN}</string>
    <string>serve</string>
    <string>--host</string><string>127.0.0.1</string>
    <string>--port</string><string>8004</string>
    <string>--context</string><string>131072</string>
    <string>--concurrency</string><string>1</string>
    <string>--prefix-cache-entries</string><string>2</string>
    <string>--dflash</string>
  </array>
  <key>WorkingDirectory</key><string>${MUSE_HOME}</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><false/>
  <key>ProcessType</key><string>Interactive</string>
  <key>StandardOutPath</key><string>${LOG_DIR}/muse-glimmer-1-5.out.log</string>
  <key>StandardErrorPath</key><string>${LOG_DIR}/muse-glimmer-1-5.err.log</string>
</dict>
</plist>
EOF
    plutil -lint "$MUSE_PLIST" >/dev/null
  fi
}

start_job() {
  local label="$1" plist="$2" port="$3"
  local error_log
  if job_loaded "$label"; then
    if ! endpoint_ready "$port"; then
      launchctl kickstart -k "${DOMAIN}/${label}"
    fi
  else
    launchctl bootstrap "$DOMAIN" "$plist"
  fi
  if ! wait_endpoint_ready "$port"; then
    echo "Service ${label} did not become ready on port ${port}." >&2
    if [[ "$label" == "$MUSE_LABEL" ]]; then
      error_log="${LOG_DIR}/muse-glimmer-1-5.err.log"
    else
      error_log="${LOG_DIR}/splash-qwen4-q6.err.log"
    fi
    [[ -f "$error_log" ]] && tail -40 "$error_log" >&2 || true
    return 1
  fi
}

show_status() {
  if endpoint_ready 8002; then
    echo "Splash-M1 / Qwen4: active at http://127.0.0.1:8002/v1"
  else
    echo "Splash-M1 / Qwen4: stopped"
  fi
  if endpoint_ready 8004; then
    echo "Muse Glimmer 1.5: active at http://127.0.0.1:8004/v1"
  else
    echo "Muse Glimmer 1.5: stopped"
  fi
}

case "$ACTION" in
  status)
    show_status
    ;;
  splash)
    stop_job "$MUSE_LABEL" "$MUSE_PLIST" 8004
    if [[ ! -f "$SPLASH_PLIST" ]]; then
      echo "Splash LaunchAgent plist not found: ${SPLASH_PLIST}" >&2
      exit 1
    fi
    start_job "$SPLASH_LABEL" "$SPLASH_PLIST" 8002
    echo "Now active: Splash-M1 / Qwen4 at http://127.0.0.1:8002/v1"
    ;;
  muse)
    stop_job "$SPLASH_LABEL" "$SPLASH_PLIST" 8002
    make_muse_plist
    start_job "$MUSE_LABEL" "$MUSE_PLIST" 8004
    echo "Now active: Muse Glimmer 1.5 at http://127.0.0.1:8004/v1"
    ;;
  -h|--help|help)
    usage
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac
