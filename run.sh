#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
MODEL="unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL"
HOST="127.0.0.1"
PORT="8002"
BASE_URL="http://${HOST}:${PORT}"
LOG_FILE="$ROOT/splash-m1.log"
PID_FILE="$ROOT/splash-m1.pid"

model_ready() {
  curl -fsS --max-time 3 "$BASE_URL/v1/models" 2>/dev/null |
    jq -e --arg model "$MODEL" 'any(.data[]?; .id == $model)' >/dev/null 2>&1
}

print_info() {
  printf '服务已启动\n'
  printf '模型：%s\n' "$MODEL"
  printf '接口：%s/v1\n' "$BASE_URL"
  printf '网页：%s\n' "$BASE_URL"
  printf '上下文：32K\n'
  printf '图片输入：已启用\n'
  printf '日志：%s\n' "$LOG_FILE"
}

if ! command -v splash-m1 >/dev/null 2>&1; then
  printf '找不到 splash-m1，请先安装 Splash-M1。\n' >&2
  exit 127
fi
if ! command -v curl >/dev/null 2>&1 || ! command -v jq >/dev/null 2>&1; then
  printf 'run.sh 需要 curl 和 jq。\n' >&2
  exit 127
fi

if model_ready; then
  print_info
  exit 0
fi

if curl -fsS --max-time 3 "$BASE_URL/v1/models" >/dev/null 2>&1; then
  printf '端口 %s 已被其他模型服务占用，当前不是 %s。\n' "$PORT" "$MODEL" >&2
  exit 1
fi

mkdir -p "$(dirname "$LOG_FILE")"
printf '正在后台启动 Splash-M1，模型加载可能需要几十秒。\n'
nohup splash-m1 serve \
  --model "$MODEL" \
  --host "$HOST" \
  --port "$PORT" \
  --max-context 32768 \
  --max-cache-disk 0 \
  </dev/null >"$LOG_FILE" 2>&1 &
server_pid=$!
printf '%s\n' "$server_pid" >"$PID_FILE"

for attempt in $(seq 1 3600); do
  if model_ready; then
    print_info
    exit 0
  fi
  if ! kill -0 "$server_pid" 2>/dev/null; then
    printf 'Splash-M1 启动失败。最近日志：\n' >&2
    tail -n 30 "$LOG_FILE" >&2 || true
    exit 1
  fi
  sleep 2
done

printf '等待 Splash-M1 就绪超时。日志：%s\n' "$LOG_FILE" >&2
exit 1
