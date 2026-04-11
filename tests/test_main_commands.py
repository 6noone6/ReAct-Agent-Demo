from main import build_agent_request, normalize_command


def test_normalize_exit_commands():
    assert normalize_command("exit") == "exit"
    assert normalize_command("  QUIT  ") == "exit"


def test_normalize_help_and_summary():
    assert normalize_command("/help") == "help"
    assert normalize_command(" /summary ") == "summary"


def test_normalize_chat_fallback():
    assert normalize_command("hello") == "chat"


def test_build_agent_request_for_summary_not_magic_string():
    payload = build_agent_request("/summary")
    assert payload["input_mode"] == "summary"
    assert payload["query"] != "session finish"


def test_build_agent_request_for_chat():
    payload = build_agent_request("hello")
    assert payload == {"input_mode": "chat", "query": "hello"}
