import argparse

from config import load_settings
from logger import log_chat, log_parse_error
from prompts import PERSONAS
from schemas import AgentResponse, parse_agent_response

Message = dict[str, str]

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Code Tutor structured chat agent")
    parser.add_argument(
        "--persona",
        choices=sorted(PERSONAS),
        default="code_tutor",
        help="选择 Agent 人设，默认是 code_tutor。",
    )
    return parser.parse_args()

def trim_history(messages: list[Message], max_messages: int) -> list[Message]:
    system_message = messages[:1]
    history = messages[1:]
    if len(history) > max_messages:
        history = history[-max_messages:]
    return system_message + history

def render_output(parsed: AgentResponse) -> None:
    print(f"\nAgent：{parsed['reply']}")
    print(
        f"意图：{parsed['intent']} | "
        f"状态：{parsed['emotion']} | "
        f"下一步：{parsed['next_action']}"
    )
    print(f"置信度：{parsed['confidence']:.2f}")

def fallback_response(raw_text: str) -> AgentResponse:
    return {
        "reply": raw_text.strip() or "模型没有返回有效内容，请你再发一次问题。",
        "intent": "other",
        "emotion": "neutral",
        "next_action": "重新描述问题，并补充代码、报错信息或运行环境。",
        "confidence": 0.3,
    }

def call_deepseek(setting, messages: list[Message]) -> str:
    try:
        from anthropic import Anthropic
    except ImportError as error:
        raise RuntimeError(
            "缺少 anthropic 依赖。请先运行：pip install anthropic python-dotenv"
        ) from error

    llm_client = Anthropic(
        api_key=setting.api_key,
        base_url=setting.base_url,
    )
    system_text = messages[0]["content"]
    chat_messages = messages[1:]

    response = llm_client.messages.create(
        model=setting.model,
        max_tokens=setting.max_tokens,
        temperature=setting.temperature,
        system=system_text,
        messages=chat_messages,
    )

    return "".join(
        block.text
        for block in response.content
        if getattr(block, "type", "") == "text"
    )


def main() -> None:
    args = parse_args()
    setting = load_settings()
    messages: list[Message] = [{"role": "system", "content": PERSONAS[args.persona]}]

    print(f"代码助教 Agent 已启动。当前模型：{setting.model}")
    print(f"当前 persona：{args.persona}")
    print("输入 exit 或 quit 退出。")

    while True:
        user_text = input("\n你：").strip()
        if user_text.lower() in {"exit", "quit"}:
            print("Agent：已退出，下次再见。")
            break
        if not user_text:
            print("请输入内容，或输入 quit 退出。")
            continue

        messages.append({"role": "user", "content": user_text})
        messages = trim_history(messages, max_messages=setting.max_history)

        try:
            raw_text = call_deepseek(setting, messages)
        except Exception as error:
            print("Agent：模型调用失败，请检查 API 配置/网络。")
            log_parse_error(user_text, "", f"api_call_failed: {error}")
            messages.pop()
            continue

        try:
            parsed = parse_agent_response(raw_text)
            status = "success"
        except Exception as error:
            log_parse_error(user_text, raw_text, str(error))
            parsed = fallback_response(raw_text)
            status = "parse_failed_fallback"

        messages.append({"role": "assistant", "content": raw_text})
        render_output(parsed)
        log_chat(user_text, raw_text, parsed, status=status)


if __name__ == "__main__":
    main()
