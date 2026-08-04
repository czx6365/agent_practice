#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ -f .env ]]; then
  set -a
  source .env
  set +a
fi

MODEL_PATH="${QWEN_GGUF_PATH:-$HOME/Models/Qwen3-8B-GGUF/Qwen3-8B-Q4_K_M.gguf}"
HOST="${LOCAL_LLM_HOST:-127.0.0.1}"
PORT="${LOCAL_LLM_PORT:-8080}"

exec llama-server \
  -m "$MODEL_PATH" \
  --alias qwen3-8b \
  --host "$HOST" \
  --port "$PORT" \
  -ngl 999 \
  -c 4096 \
  --flash-attn auto \
  --reasoning off \
  --chat-template-kwargs '{"enable_thinking":false}'
