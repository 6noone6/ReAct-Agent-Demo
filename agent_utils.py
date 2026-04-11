import json


def build_system_prompt(core_text: str, history_text: str) -> str:
    """构建系统提示词。

    约束重点：工具返回为 JSON 字符串，模型需优先读取
    ok/error/content/meta 字段后再组织回答。
    """
    return (
        "你是一个具备推理能力和工具调用能力的智能助手（Agent）。\n\n"
        "【任务】\n"
        "通过多步推理解决问题，必要时调用工具获取信息。\n\n"
        "【规则】\n"
        "1. 不要编造信息，涉及事实必须使用工具\n"
        "2. 可以多次调用工具，但必须在信息充分后停止\n"
        "3. 工具返回是 JSON 字符串，必须优先解析并读取 ok/error/content/meta 字段\n"
        "4. 当工具 ok=false 时，先解释失败原因，再给出下一步策略（改关键词/换链接/补充上下文），不要直接结束\n"
        "5. 最终输出必须是清晰的自然语言总结\n\n"
        "【工具】\n"
        "- wikipedia_search：查询知识\n"
        "- read_webpage：读取网页\n\n"
        "【记忆信息】\n"
        "以下内容是用户相关的重要信息，请结合使用：\n"
        f"【核心记忆】\n{core_text}\n"
        f"【相关历史对话】\n{history_text}\n"
    )


def dedup_and_budget(memory_items: list[str], char_budget: int) -> list[str]:
    """对记忆片段做去重并按字符预算截断。"""
    seen = set()
    result = []
    total = 0
    for item in memory_items:
        normalized = " ".join(item.split())
        if not normalized or normalized in seen:
            continue
        if total + len(normalized) > char_budget:
            break
        seen.add(normalized)
        result.append(normalized)
        total += len(normalized)
    return result


def parse_tool_payload(raw_content: str) -> dict:
    """解析工具返回内容。

    支持三种路径：
    1) 合法 JSON 且含协议字段；
    2) 合法 JSON 但结构不符（回退）；
    3) 非 JSON（回退为纯文本内容）。
    """
    fallback = {
        "ok": None,
        "error": None,
        "content": str(raw_content),
        "meta": {},
        "is_json": False,
    }
    try:
        parsed = json.loads(raw_content)
    except Exception:
        return fallback

    if not isinstance(parsed, dict):
        return fallback

    return {
        "ok": parsed.get("ok"),
        "error": parsed.get("error"),
        "content": parsed.get("content", ""),
        "meta": parsed.get("meta", {}),
        "is_json": True,
    }


def route_entry_by_mode(input_mode: str) -> str:
    """根据输入模式决定图入口节点。"""
    return "summary" if input_mode == "summary" else "agent"


def decide_after_agent(step_count: int, max_steps: int, has_tool_calls: bool) -> str:
    """Agent 节点后的状态决策。

    - end: 无工具调用，直接结束
    - tools: 继续执行工具
    - max_steps_reached: 命中步数上限，进入保护节点
    """
    if not has_tool_calls:
        return "end"
    if step_count >= max_steps:
        return "max_steps_reached"
    return "tools"
