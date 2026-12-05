#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
base='https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/resolve/main'

fetch() {
  local filename="$1" expected="$2" actual
  if [[ ! -f "$filename" ]] || [[ "$(stat -f %z "$filename" 2>/dev/null || stat -c %s "$filename")" -lt "$3" ]]; then
    curl -fL -C - --retry 10 --retry-delay 5 --connect-timeout 30 "$base/$filename" -o "$filename"
  fi
  echo "Verifying $filename ..."
  actual="$(shasum -a 256 "$filename" | awk '{print $1}')"
  if [[ "$actual" != "$expected" ]]; then
    echo "Checksum mismatch for $filename: $actual" >&2
    echo 'Remove a corrupt file or resume an incomplete download, then retry.' >&2
    exit 1
  fi
}

fetch 'Qwen4-35B-A3B-Uncensored-AD-IQ2_XS.gguf' 'ba60e8649bc513ef28d8da0b2bd9ed647cfc1dc841cf50ccd442f483f8ea6e54' 24229947680
fetch 'mmproj-Qwen4-35B-A3B-F16.gguf' '2cbab98319622627295d8bc182e79e504e5417c868633119fe1c0037561f1855' 899283104
echo 'Downloads verified.'
