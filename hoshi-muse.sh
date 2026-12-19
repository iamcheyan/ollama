#!/bin/bash
set -euo pipefail
exec hoshi -thinking on -provider openai -model glimmer_1_5 -endpoint http://127.0.0.1:8004/v1/chat/completions "$@"
