from typing import Dict, Callable, Any

from tools.web_scraper import read_webpage
from tools.wikipedia_tool import wikipedia_search


# ---------------------------------------------------------
# 3. 核心组件：工具箱 (Tools)
# ---------------------------------------------------------
class Tools:
    """统一管理 Agent 可用工具。

    - tool_map: 实际传给 LangGraph ToolNode 的可调用函数映射。
    - tool_schemas: 工具描述文档（当前版本主要用于说明，不直接驱动 bind_tools）。
    """

    def __init__(self):
        self.tool_map = {
            "wikipedia_search": wikipedia_search,
            "read_webpage": read_webpage
        }
        self.tool_schemas = [
            {
                "type": "function",
                "function": {
                    "name": "wikipedia_search",
                    "description": "在维基百科上执行全文搜索。注意：由于是基于关键词匹配，返回的结果中可能包含文不对题的噪音数据。请务必运用你的阅读理解能力，剔除无关信息，只提取真正与用户问题相关的核心知识进行回答。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "keyword": {
                                "type": "string",
                                "description": "要搜索的核心关键词，尽量精简。"
                            }
                        },
                        "required": ["keyword"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "read_webpage",
                    "description": "抓取指定 URL 的网页，并提取其中的纯文本内容。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "description": "指定的 URL "
                            }
                        },
                        "required": ["url"]
                    }
                }
            }
        ]

    def get_tool_map(self) -> Dict[str, Callable]:
        """获取工具名称到函数对象的映射"""
        return self.tool_map

    def get_tool_schemas(self) -> list[Dict[str, Any]]:
        """生成供大模型阅读的工具说明文档
            使用  JSON Schema  定义工具"""
        return self.tool_schemas
