from agent_utils import parse_tool_payload


def test_parse_tool_payload_success_json():
    parsed = parse_tool_payload('{"ok": true, "error": null, "content": "abc", "meta": {"k": 1}}')
    assert parsed["is_json"] is True
    assert parsed["ok"] is True
    assert parsed["content"] == "abc"
    assert parsed["meta"]["k"] == 1


def test_parse_tool_payload_failure_json():
    parsed = parse_tool_payload('{"ok": false, "error": "timeout", "content": "", "meta": {}}')
    assert parsed["is_json"] is True
    assert parsed["ok"] is False
    assert parsed["error"] == "timeout"


def test_parse_tool_payload_invalid_json_fallback():
    raw = "plain text result"
    parsed = parse_tool_payload(raw)
    assert parsed["is_json"] is False
    assert parsed["content"] == raw
