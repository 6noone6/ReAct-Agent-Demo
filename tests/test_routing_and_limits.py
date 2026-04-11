from agent_utils import decide_after_agent, route_entry_by_mode


def test_route_entry_by_mode():
    assert route_entry_by_mode("summary") == "summary"
    assert route_entry_by_mode("chat") == "agent"
    assert route_entry_by_mode("anything_else") == "agent"


def test_decide_after_agent_end_when_no_tool_calls():
    assert decide_after_agent(step_count=1, max_steps=5, has_tool_calls=False) == "end"


def test_decide_after_agent_go_tools_before_limit():
    assert decide_after_agent(step_count=2, max_steps=5, has_tool_calls=True) == "tools"


def test_decide_after_agent_hits_max_steps():
    assert decide_after_agent(step_count=5, max_steps=5, has_tool_calls=True) == "max_steps_reached"
