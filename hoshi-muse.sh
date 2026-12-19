#!/bin/bash
set -euo pipefail
exec hoshi -provider openai -model glimmer_1_5 -endpoint http://127.0.0.1:8004/v1/chat/completions "$@"
