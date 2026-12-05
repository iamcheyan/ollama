#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
KEY_FILE="${HOME}/.omlx/local-test-api-key"
if [[ ! -x "${HOME}/.omlx/bin/omlx" ]]; then
  echo "oMLX CLI not found at ~/.omlx/bin/omlx; install the official oMLX app first." >&2
  exit 1
fi
if [[ ! -f "$KEY_FILE" ]]; then
  echo "Missing local API key at $KEY_FILE. Create a private local key before starting." >&2
  exit 1
fi
exec "$HOME/.omlx/bin/omlx" serve \
  --model-dir "$ROOT/omlx-models" \
  --host 127.0.0.1 \
  --port 8000 \
  --api-key "$(cat "$KEY_FILE")" \
  --memory-guard balanced \
  --log-level info
