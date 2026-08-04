import os
from pathlib import Path

import httpx
from openai import OpenAI


def load_env(path: str = ".env") -> None:
    env_path = Path(__file__).with_name(path)
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            continue
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()

client = OpenAI(
    api_key=os.getenv("LOCAL_LLM_API_KEY", "not-needed"),
    base_url=os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:8080/v1"),
    http_client=httpx.Client(trust_env=False, timeout=120.0),
)

response = client.chat.completions.create(
    model=os.getenv("LOCAL_LLM_MODEL", "qwen3-8b"),
    messages=[
        {"role": "system", "content": "你是一个诚实的助手。对于实时信息、私人信息或无法确认的事实，必须说明自己无法获取，不要编造。"},
 {"role": "user", "content": "今天北京的天⽓怎么样？"}
    ],
    temperature=1.5,
    max_tokens=200,
)

print("回复：", response.choices[0].message.content)
