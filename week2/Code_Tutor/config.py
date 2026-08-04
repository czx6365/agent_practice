import os
from dataclasses import dataclass
from pathlib import Path
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


PROJECT_DIR = Path(__file__).resolve().parent
ROOT_DIR = PROJECT_DIR.parent.parent
ENV_PATH = ROOT_DIR / ".env"


def load_env_file() -> None:
    if load_dotenv is not None:
        load_dotenv(ENV_PATH, override=False)
        return

    if not ENV_PATH.exists():
        return

    for raw_line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key.strip(), value)


@dataclass(frozen=True)
class Settings:
    model: str
    api_key: str
    base_url: str
    temperature: float = 0.2
    max_history: int = 12
    max_tokens: int = 1000


def load_settings() -> Settings:
    load_env_file()

    api_key = os.getenv("ANTHROPIC_AUTH_TOKEN")
    model = os.getenv("ANTHROPIC_MODEL")
    base_url = os.getenv("ANTHROPIC_BASE_URL") or "https://api.deepseek.com/anthropic"
    missing_hint = (
        "请在仓库根目录 .env 中设置 ANTHROPIC_AUTH_TOKEN、"
        "ANTHROPIC_MODEL 和 ANTHROPIC_BASE_URL。"
    )

    if not api_key:
        raise RuntimeError(f"没有找到 API Key。{missing_hint}")
    if not model:
        raise RuntimeError(f"没有找到模型名称。{missing_hint}")

    return Settings(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
        max_history=int(os.getenv("MAX_HISTORY", "12")),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "1000")),
    )
