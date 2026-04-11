# Agent Demo

一个基于 LangGraph 的 ReAct Agent Demo，支持：

- 工具调用（Wikipedia 搜索、网页读取）
- 长期记忆（ChromaDB）
- 会话检查点（SQLite）
- 命令行交互（`/help`、`/summary`、`exit`）

## 安装

生产运行（仅运行依赖）：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

开发与测试（包含测试依赖）：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

## 环境变量

在项目根目录创建 `.env`：

```env
OPENAI_API_KEY=your_api_key
OPENAI_API_BASE=https://your-openai-compatible-endpoint/v1
OPENAI_MODEL=gpt-5-chat-latest
```

如果缺失关键配置，程序会在启动时给出明确错误并退出。

## 运行

```bash
python main.py
```

## 代码导读

- `main.py`：命令行入口，负责命令解析与结构化请求组装
- `agent_core.py`：LangGraph 编排核心（路由、工具循环、步数保护、记忆写入）
- `agent_utils.py`：提示词模板、记忆预算、工具 JSON 解析与路由决策工具函数
- `tools/`：外部工具实现（统一返回 `ok/error/content/meta`）
- `memory/chroma_manager.py`：向量记忆读写访问层
- `llm/model.py`：模型配置和启动校验

执行流程（文字版）：

1. CLI 将输入映射为 `input_mode + query`
2. 图入口按 `input_mode` 路由到 `agent` 或 `summary`
3. `agent` 需要工具时进入 `tools` 并循环
4. 达到 `max_steps` 时进入 `max_steps_guard` 保护节点
5. 结束后返回答案并写入 `chat_history`

启动后可用命令：

- `/help` 查看帮助
- `/summary` 触发会话总结并写入长期记忆
- `exit` / `quit` 退出

## 命令协议与路由

- 输入会被映射为结构化请求：`input_mode` + `query`
- `input_mode=chat` 进入普通对话分支
- `input_mode=summary` 进入总结分支
- `/summary` 不再使用魔法字符串触发路由

## 工具 JSON 契约

工具返回 JSON 字符串，统一字段如下：

- `ok`: 是否成功
- `error`: 失败原因（失败时）
- `content`: 核心文本内容
- `meta`: 额外元数据（例如 source_url/status_code）

Agent 会优先解析上述字段；当 `ok=false` 时，会在回答中说明失败原因并给出下一步策略。

## max_steps 终止机制

- Agent state 维护 `step_count`
- 每次经过 `agent` 节点后递增计数
- 当计数达到 `max_steps` 且仍需要继续工具调用时，进入 `max_steps_guard` 节点并结束
- 日志会输出：`Reached max_steps -> enter max_steps_guard -> end`

## 测试

```bash
python -m pytest -q
```

测试覆盖：

- 命令路由
- 启动配置校验
- 工具成功/失败路径
- prompt 模板与记忆预算逻辑
- summary 路由（非魔法字符串）
- max_steps 图内终止分支
- 工具 JSON 解析（success/failure/invalid JSON）

## 常见问题

- 启动报错 `缺少 OPENAI_API_KEY`：检查 `.env` 是否配置。
- 启动报错 `缺少 OPENAI_API_BASE`：请填写兼容 OpenAI 的 base URL。
- 工具调用失败：网络不可达时会返回结构化错误，Agent 会给出解释。
- 触发步数上限：会进入保护节点并给出下一步建议，避免无限工具循环。

## 目录说明

- `main.py`：CLI 入口与命令协议
- `agent_core.py`：ReAct 编排、记忆检索和写入
- `llm/model.py`：模型配置与校验
- `memory/chroma_manager.py`：ChromaDB 访问层
- `tools/`：工具实现
- `utils/logging_config.py`：统一日志配置
- `tests/`：单元与轻量集成测试
