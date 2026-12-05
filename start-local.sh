#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
cli="$PWD/runtime/Ollama.app/Contents/Resources/ollama"
export OLLAMA_HOST=127.0.0.1:11435
if [[ ! -x "$cli" ]]; then
  echo 'Runtime missing: install Ollama 0.40.21+ into runtime/Ollama.app first.' >&2
  exit 1
fi
if curl -fsS --max-time 2 "http://$OLLAMA_HOST/api/version" >/dev/null 2>&1; then
  echo "Ollama is already running on $OLLAMA_HOST"
else
  nohup "$cli" serve > "$PWD/server.log" 2>&1 < /dev/null &
  for i in {1..30}; do
    if curl -fsS --max-time 2 "http://$OLLAMA_HOST/api/version" >/dev/null 2>&1; then break; fi
    sleep 1
  done
fi
curl -fsS --max-time 2 "http://$OLLAMA_HOST/api/version"
echo
printf 'To chat: OLLAMA_HOST=%s %q run qwen4-35b-a3b-uncensored\n' "$OLLAMA_HOST" "$cli"
