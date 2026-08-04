#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
source venv/bin/activate

if [[ -f .env ]]; then
  set -a
  source .env
  set +a
fi

export LOCAL_LLM_BASE_URL="${LOCAL_LLM_BASE_URL:-http://127.0.0.1:8080/v1}"
export LOCAL_LLM_MODEL="${LOCAL_LLM_MODEL:-qwen3-8b}"
export NO_PROXY="${NO_PROXY:-localhost,127.0.0.1,::1}"
export no_proxy="${no_proxy:-localhost,127.0.0.1,::1}"

if [[ -z "${TAVILY_API_KEY:-}" ]]; then
  echo "TAVILY_API_KEY is not set."
  echo "Run: export TAVILY_API_KEY=\"your Tavily key\""
  exit 1
fi

python agent1.py
