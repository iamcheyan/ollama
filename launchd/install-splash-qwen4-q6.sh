#!/bin/bash
set -euo pipefail

# Install/reinstall the user-level macOS launchd service for Splash-M1 Q6.
# Override any path or setting with SPLASH_ROOT, MODEL_DIR, DRAFT_MODEL_DIR,
# PORT, or CONTEXT before running this script.

LABEL="com.iamcheyan.splash-qwen4-q6"
SPLASH_ROOT="${SPLASH_ROOT:-$HOME/Applications/splash-1.7.7-m1-arm64-macos26}"
MODEL_CACHE="$HOME/.cache/huggingface/hub/models--mlx-community--Qwen4-35B-A3B-6bit"
if [[ -z "${MODEL_DIR:-}" ]]; then
  if [[ -f "$MODEL_CACHE/refs/main" ]]; then
    MODEL_REVISION="$(tr -d '\r\n' < "$MODEL_CACHE/refs/main")"
    MODEL_DIR="$MODEL_CACHE/snapshots/$MODEL_REVISION"
  else
    MODEL_DIR="$(ls -dt "$MODEL_CACHE"/snapshots/* 2>/dev/null | head -1 || true)"
  fi
fi
DRAFT_MODEL_DIR="${DRAFT_MODEL_DIR:-$HOME/.local/share/splash-m1/qwen4-dflash2}"
PORT="${PORT:-8002}"
CONTEXT="${CONTEXT:-512K}"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

[[ -x "$SPLASH_ROOT/python/bin/python3" ]] || { echo "Splash Python not found: $SPLASH_ROOT" >&2; exit 1; }
[[ -d "$MODEL_DIR" ]] || { echo "Q6 model directory not found: ${MODEL_DIR:-unset}" >&2; exit 1; }
[[ -d "$DRAFT_MODEL_DIR" ]] || { echo "DFlash2 directory not found: $DRAFT_MODEL_DIR" >&2; exit 1; }

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
python3 - "$PLIST" "$LABEL" "$HOME" "$SPLASH_ROOT" "$MODEL_DIR" "$DRAFT_MODEL_DIR" "$PORT" "$CONTEXT" <<'PY'
import plistlib, sys
path, label, home, root, model, draft, port, context = sys.argv[1:]
plist = {
    "Label": label,
    "ProgramArguments": [
        f"{root}/python/bin/python3", "-u", "-P", "-m", "install.launcher", "serve",
        "--model", "mlx-community/Qwen4-35B-A3B-6bit", "--model-dir", model,
        "--draft-model", draft, "--host", "127.0.0.1", "--port", port,
        "--max-context", context, "--max-cache-disk", "0",
        "--default-reasoning-effort", "none", "--offline",
    ],
    "WorkingDirectory": root,
    "EnvironmentVariables": {
        "PYTHONPATH": root,
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_VERBOSITY": "error",
    },
    "RunAtLoad": True,
    "KeepAlive": True,
    "ThrottleInterval": 15,
    "ProcessType": "Interactive",
    "StandardOutPath": f"{home}/Library/Logs/splash-qwen4-q6.out.log",
    "StandardErrorPath": f"{home}/Library/Logs/splash-qwen4-q6.err.log",
}
with open(path, "wb") as f:
    plistlib.dump(plist, f, sort_keys=False)
print(f"Wrote {path}")
PY

DOMAIN="gui/$(id -u)"
if launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1; then
  launchctl bootout "$DOMAIN/$LABEL"
fi
launchctl bootstrap "$DOMAIN" "$PLIST"
echo "Installed $LABEL. It starts at user login and launchd restarts it if it exits."
echo "Health check: curl -fsS http://127.0.0.1:$PORT/health"
