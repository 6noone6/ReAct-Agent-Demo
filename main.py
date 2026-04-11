"""命令行入口。

职责：
1) 解析用户输入命令；
2) 组装结构化请求（input_mode/query）；
3) 调用 Agent 并打印结果。
"""

from utils.logging_config import setup_logging


def print_help() -> None:
    """打印可用命令说明。"""
    print("可用命令:")
    print("  /help      查看帮助")
    print("  /summary   触发会话总结并写入长期记忆")
    print("  exit/quit  退出程序")


def normalize_command(user_input: str) -> str:
    """将原始输入归一化为内部命令类型。"""
    normalized = user_input.strip()
    lowered = normalized.lower()

    if lowered in {"exit", "quit"}:
        return "exit"
    if lowered == "/help":
        return "help"
    if lowered == "/summary":
        return "summary"
    return "chat"


def build_agent_request(user_input: str) -> dict:
    """将输入映射为结构化请求。

    - chat: 普通问答
    - summary: 触发会话总结分支
    """
    command = normalize_command(user_input)
    if command == "summary":
        return {"input_mode": "summary", "query": "请总结当前会话"}
    return {"input_mode": "chat", "query": user_input}


def run_cli() -> None:
    """启动 CLI 主循环。"""
    from agent_core import ReActAgent
    from llm.model import Model
    from tools.tools_manager import Tools

    setup_logging()

    model = Model()
    model.validate_startup_config()

    tools_manager = Tools()
    agent = ReActAgent(tools_manager=tools_manager, model=model)

    current_user_id = input("🔑 请输入您的专属通行证 ID (例如 user_123): ").strip()
    if not current_user_id:
        current_user_id = "default_user"
    print(f"✅ 登录成功！当前档案槽位：{current_user_id}")
    print_help()

    while True:
        try:
            user_input = input("\n请输入: ")
            if not user_input.strip():
                continue

            # 先处理纯命令，再处理需要进 Agent 的请求。
            command = normalize_command(user_input)
            if command == "exit":
                print("再见！")
                break
            if command == "help":
                print_help()
                continue

            request = build_agent_request(user_input)
            response = agent.run(
                query=request["query"],
                thread_id=current_user_id,
                input_mode=request["input_mode"],
            )

            if response:
                print(f"\n🤖 {response}")
            else:
                print("\n🤖 本次未生成有效回复，请稍后重试。")

        except KeyboardInterrupt:
            print("\n接收到中断信号，Agent 已安全关闭。再见！")
            break
        except EOFError:
            print("\n接收到 EOF 结束信号，Agent 已退出。再见！")
            break
        except Exception as e:
            print(f"\n系统发生未预期错误: {e}")
            print("Agent 已拦截异常，你可以继续输入新的问题。")


if __name__ == "__main__":
    run_cli()
