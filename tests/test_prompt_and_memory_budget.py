from agent_utils import build_system_prompt, dedup_and_budget


def test_build_system_prompt_contains_memory_sections():
    prompt = build_system_prompt("core info", "history info")
    assert "【核心记忆】" in prompt
    assert "core info" in prompt
    assert "【相关历史对话】" in prompt
    assert "history info" in prompt
    assert "ok/error/content/meta" in prompt


def test_dedup_and_budget():
    items = ["a a", "a   a", "bbb", "cccc"]
    result = dedup_and_budget(items, char_budget=5)
    assert result == ["a a"]
