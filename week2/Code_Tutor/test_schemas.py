import json
import unittest

from schemas import parse_agent_response


def make_payload(**overrides):
    payload = {
        "reply": "这是给用户看的回复。",
        "intent": "debugging",
        "emotion": "confused",
        "next_action": "检查变量是否先定义再使用。",
        "confidence": 0.9,
    }
    payload.update(overrides)
    return json.dumps(payload, ensure_ascii=False)


class TestParseAgentResponse(unittest.TestCase):
    def test_valid_json_can_parse(self):
        parsed = parse_agent_response(make_payload())

        self.assertEqual(parsed["reply"], "这是给用户看的回复。")
        self.assertEqual(parsed["intent"], "debugging")
        self.assertEqual(parsed["emotion"], "confused")
        self.assertEqual(parsed["next_action"], "检查变量是否先定义再使用。")
        self.assertEqual(parsed["confidence"], 0.9)

    def test_missing_field_raises_value_error(self):
        payload = {
            "reply": "缺少 intent。",
            "emotion": "confused",
            "next_action": "补齐字段。",
            "confidence": 0.8,
        }

        with self.assertRaises(ValueError):
            parse_agent_response(json.dumps(payload, ensure_ascii=False))

    def test_reply_must_be_string(self):
        with self.assertRaises(TypeError):
            parse_agent_response(make_payload(reply=123))

    def test_confidence_over_one_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_agent_response(make_payload(confidence=1.2))


if __name__ == "__main__":
    unittest.main()
