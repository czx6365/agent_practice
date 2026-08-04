import json
from datetime import datetime
from pathlib import Path 

LOG_DIR=Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

CHAT_LOG = LOG_DIR / "chat_log.jsonl"
PARSE_ERROR_LOG = LOG_DIR / "parse_errors.jsonl"

def write_jsonl(path: Path, item: dict):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def log_chat(user_text: str, raw_output: str, parsed: dict, status: str = "success"):
    write_jsonl(CHAT_LOG, {
        "time": datetime.now().isoformat(),
        "user_text": user_text,
        "raw_output": raw_output,
        "parsed": parsed,
        "status": status
    })


def log_parse_error(user_text: str, raw_output: str, error: str):
    write_jsonl(PARSE_ERROR_LOG, {
        "time": datetime.now().isoformat(),
        "user_text": user_text,
        "raw_output": raw_output,
        "error": error,
        "status": "parse_failed"
    })
