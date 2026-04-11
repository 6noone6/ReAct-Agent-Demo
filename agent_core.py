import logging
import sqlite3
import uuid
from datetime import datetime
from typing import Annotated, Optional, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from agent_utils import (
    build_system_prompt,
    dedup_and_budget,
    decide_after_agent,
    parse_tool_payload,
    route_entry_by_mode,
)
from memory.chroma_manager import ChromaManager

load_dotenv()

logger = logging.getLogger("AgentCore")


class AgentState(TypedDict):
    """图运行时状态。

    字段说明：
    - messages: 对话与工具消息（LangGraph 追加语义）
    - input_mode: chat 或 summary，决定入口路由
    - step_count: 已执行的 agent 节点次数
    - max_steps: 允许的最大推理步数
    - last_tool_error: 最近一次工具失败原因（可选）
    """

    messages: Annotated[list, add_messages]
    input_mode: str
    step_count: int
    max_steps: int
    last_tool_error: str


def route_user_input(state: AgentState) -> str:
    """图入口路由：根据结构化 input_mode 选择 summary 或 agent。"""
    return route_entry_by_mode(state.get("input_mode", "chat"))


def should_continue(state: AgentState) -> str:
    """agent 节点后路由。

    根据是否仍需工具调用、以及是否达到 max_steps 决定走向：
    tools / end / max_steps_reached。
    """
    last_message = state["messages"][-1]
    has_tool_calls = bool(getattr(last_message, "tool_calls", None))
    if has_tool_calls:
        for tool in last_message.tool_calls:
            logger.info("Decide tool call: '%s', args: %s", tool["name"], tool["args"])
    next_step = decide_after_agent(
        step_count=state.get("step_count", 0),
        max_steps=state.get("max_steps", 5),
        has_tool_calls=has_tool_calls,
    )
    if next_step == "max_steps_reached":
        logger.warning("Reached max steps in graph: %s", state.get("max_steps", 5))
    if next_step == "end":
        logger.info("Model finished tool loop, preparing final answer")
    return next_step


class ReActAgent:
    """ReAct Agent 核心编排器。

    流程拓扑（简化）：
    entry -> agent -> tools(loop) -> end
                    \-> max_steps_guard -> end
    或 entry(summary) -> summary -> end
    """

    def __init__(self, tools_manager, model, max_steps: int = 5):
        self.max_steps = max_steps
        self.memory = ChromaManager("./agent_memory_db")

        tool_list = list(tools_manager.get_tool_map().values())
        self.llm = model.get_openai_model()
        self.llm_with_tools = self.llm.bind_tools(tool_list)

        # 构建状态图并注册节点。
        workflow = StateGraph(AgentState)
        official_tool_node = ToolNode(tool_list)

        workflow.add_node("agent", self.call_model)
        workflow.add_node("tools", official_tool_node)
        workflow.add_node("summary", self.do_summarize)
        workflow.add_node("max_steps_guard", self.on_max_steps_reached)

        workflow.set_conditional_entry_point(
            route_user_input,
            path_map={"agent": "agent", "summary": "summary", "end": END},
        )

        workflow.add_conditional_edges(
            "agent",
            should_continue,
            {
                "tools": "tools",
                "end": END,
                "max_steps_reached": "max_steps_guard",
            },
        )
        workflow.add_edge("tools", "agent")
        workflow.add_edge("summary", END)
        workflow.add_edge("max_steps_guard", END)

        self.conn = sqlite3.connect("agent_checkpoints.db", check_same_thread=False)
        memory_saver = SqliteSaver(self.conn)
        self.app = workflow.compile(checkpointer=memory_saver)

    def call_model(self, state: AgentState):
        """调用大模型执行一步推理，并递增 step_count。"""
        logger.info("Model starts reasoning")
        response = self.llm_with_tools.invoke(state["messages"])
        return {
            "messages": [response],
            "step_count": state.get("step_count", 0) + 1,
        }

    def do_summarize(self, state: AgentState, config: RunnableConfig) -> dict:
        """会话总结节点：提炼摘要并写入 core_summary 记忆库。"""
        history_messages = state["messages"]
        current_thread_id = config["configurable"]["thread_id"]
        summary_prompt = ("system", "你的任务是总结这段对话，提取关键信息作为agent的长期记忆。")

        response = self.llm.invoke([summary_prompt] + history_messages)
        summary_text = response.content

        metadata = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "type": "core_summary",
            "thread_id": current_thread_id,
        }
        unique_id = str(uuid.uuid4())
        self.memory.add_memory(
            collection_name="core_summary",
            input_=summary_text,
            id_=unique_id,
            metadata=metadata,
        )
        logger.info("Summary stored to core_summary, id=%s", unique_id)
        return {"messages": [AIMessage(content="会话总结已完成，并已写入长期记忆。")]}

    def on_max_steps_reached(self, state: AgentState) -> dict:
        """达到步数上限时的保护节点。

        输出可解释终止原因，避免无限循环。
        """
        last_error = state.get("last_tool_error")
        if not last_error:
            for msg in reversed(state.get("messages", [])):
                parsed = parse_tool_payload(getattr(msg, "content", ""))
                if parsed.get("is_json") and parsed.get("ok") is False:
                    last_error = str(parsed.get("error") or "工具返回失败")
                    break
        base = "我已达到本轮工具调用上限，暂时停止以避免无限循环。"
        if last_error:
            content = f"{base} 最近一次工具失败原因：{last_error}。建议你提供更准确关键词、可访问链接，或缩小问题范围后重试。"
        else:
            content = f"{base} 建议你提供更准确关键词、可访问链接，或缩小问题范围后重试。"
        logger.info("Enter max_steps_guard and finish")
        return {"messages": [AIMessage(content=content)]}

    def run(self, query: str, thread_id: str, input_mode: str = "chat") -> Optional[str]:
        """运行一次 Agent 主流程。

        1) 检索记忆并构建系统提示词；
        2) 启动图执行；
        3) 提取最终答案并写入 chat_history。
        """
        logger.info("Agent started with query: %s", query)

        try:
            core_memories = self.memory.query_memory("core_summary", query, n_results=5)
        except Exception as exc:
            logger.warning("Core memory query failed: %s", exc)
            core_memories = []

        core_memories = dedup_and_budget(core_memories, char_budget=1200)
        core_text = "\n".join(core_memories) if core_memories else "无"

        try:
            need_history = len(core_memories) < 3 or len(core_text) < 200
            history_memories = self.memory.query_memory("chat_history", query, n_results=5) if need_history else []
        except Exception as exc:
            logger.warning("History memory query failed: %s", exc)
            history_memories = []

        history_memories = dedup_and_budget(history_memories, char_budget=900)
        history_text = "\n".join(history_memories) if history_memories else "无"

        messages = [
            ("system", build_system_prompt(core_text, history_text)),
            ("user", query),
        ]

        thread_config = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": max(8, self.max_steps * 3),
        }

        final_update = None
        last_tool_error = ""
        try:
            initial_state = {
                "messages": messages,
                "input_mode": input_mode,
                "step_count": 0,
                "max_steps": self.max_steps,
                "last_tool_error": "",
            }
            for event in self.app.stream(initial_state, config=thread_config):
                for node_name, node_update in event.items():
                    final_update = node_update

                    if node_name == "agent":
                        current_step = node_update.get("step_count", 0)
                        msg = node_update["messages"][0]
                        if getattr(msg, "tool_calls", None):
                            logger.info("Agent step %s: tool call planned", current_step)
                        else:
                            logger.info("Agent step %s: final answer prepared", current_step)
                    elif node_name == "tools":
                        logger.info("Tool node finished")
                        for tool_msg in node_update.get("messages", []):
                            parsed = parse_tool_payload(getattr(tool_msg, "content", ""))
                            if parsed.get("is_json") and parsed.get("ok") is False:
                                last_tool_error = str(parsed.get("error") or "工具返回失败")
                                logger.warning("Tool failure detected: %s", last_tool_error)
                    elif node_name == "max_steps_guard":
                        logger.info("Reached max_steps -> enter max_steps_guard -> end")
        except Exception as exc:
            logger.exception("Graph execution failed: %s", exc)
            return f"执行过程中发生错误：{exc}。我已停止本次流程，请稍后重试。"

        if not final_update:
            return "本次没有产生有效结果，请重试。"

        final_message = final_update["messages"][-1]
        if not final_message.content:
            logger.error("Flow ended without text output")
            return "流程结束时未生成文本答案，可能是工具结果不足。你可以补充更多上下文后再试。"

        final_answer = final_message.content
        if last_tool_error and "下一步" not in final_answer and "建议" not in final_answer:
            final_answer += f"\n\n补充说明：本轮曾出现工具失败（{last_tool_error}），建议更换关键词或提供更稳定的数据源。"
        logger.info("Task completed with final answer length=%s", len(final_answer))

        memory_id = str(uuid.uuid4())
        memory_text = f"用户说：{query}\n助手回答：{final_answer}"
        memory_metadata = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "type": "chat_history",
            "thread_id": thread_id,
            "source": "run",
        }
        try:
            self.memory.add_memory(
                collection_name="chat_history",
                input_=memory_text,
                id_=memory_id,
                metadata=memory_metadata,
            )
        except Exception as exc:
            logger.warning("Save chat history failed: %s", exc)

        return final_answer
