import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


class Model:
    """模型配置与实例工厂。

    配置来源：环境变量（.env）或初始化参数。
    """

    def __init__(self, temperature=0.0, model_name: str | None = None):
        self.temperature = temperature
        self.model_name = model_name or os.getenv("OPENAI_MODEL", "gpt-5-chat-latest")
        self.base_url = os.getenv("OPENAI_API_BASE")

    def validate_startup_config(self) -> None:
        """启动前配置校验（失败快返）。"""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("缺少 OPENAI_API_KEY，请在 .env 中设置后重试。")

        if not self.base_url:
            raise ValueError("缺少 OPENAI_API_BASE，请在 .env 中设置后重试。")

        if not self.model_name:
            raise ValueError("模型名称为空，请设置 OPENAI_MODEL 或在 Model 中显式指定。")

    def get_openai_model(self):
        """创建并返回 ChatOpenAI 实例。"""
        self.validate_startup_config()
        llm = ChatOpenAI(
            model=self.model_name,
            temperature=self.temperature,
            base_url=self.base_url
        )
        return llm
