import json
from typing import TypedDict

class AgentResponse(TypedDict):
    reply: str
    intent: str
    emotion: str
    next_action: str
    confidence: float

def clean_json_text(raw: str) -> str:
        raw = raw.strip()
        # 移除 ```json 代码块标记
        if raw.startswith("```json"):
            raw = raw.removeprefix("```json").strip()
        # 移除通用 ``` 开头
        if raw.startswith("```"):
            raw = raw.removeprefix("```").strip()
        # 移除结尾 ```
        if raw.endswith("```"):
            raw = raw.removesuffix("```").strip()
        return raw
    
def parse_agent_response(raw: str)->AgentResponse:
        text=clean_json_text(raw)
        data=json.loads(text)

        required_fields = ["reply", "intent", "emotion", "next_action", "confidence"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"缺少字段: {field}")

        if not isinstance(data["reply"], str):
            raise TypeError("reply 必须是字符串")
        if not isinstance(data["intent"], str):
            raise TypeError("intent 必须是字符串")
        if not isinstance(data["emotion"], str):
            raise TypeError("emotion 必须是字符串")
        if not isinstance(data["next_action"], str):
            raise TypeError("next_action 必须是字符串")
        confidence = float(data["confidence"])
        if confidence < 0 or confidence > 1:
            raise ValueError("confidence 必须在 0 到 1 之间")

        data["confidence"] = confidence
        return data