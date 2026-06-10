import logging
import sys
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel

from app.config import settings

logger = logging.getLogger(__name__)


class LLMProvider:
    """统一大模型封装层 —— 对外暴露标准 LangChain ChatModel 接口。
    内部根据 settings.LLM_PROVIDER 自动路由，当前默认使用 DeepSeek（OpenAI 兼容协议）。"""

    _instance: Optional[BaseChatModel] = None

    @classmethod
    def get_llm(cls, temperature: float = 0.2, max_tokens: int = 2048) -> BaseChatModel:
        """获取全局单例 ChatModel。可针对一次性请求覆盖 temperature/max_tokens 走新实例。"""
        provider = settings.LLM_PROVIDER.lower()
        try:
            if provider == "deepseek":
                return ChatOpenAI(
                    api_key=settings.DEEPSEEK_API_KEY,
                    base_url=settings.DEEPSEEK_BASE_URL,
                    model=settings.DEEPSEEK_MODEL,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=60,
                )
            else:
                logger.warning(f"未知 LLM provider: {provider}，回退到 deepseek")
                return ChatOpenAI(
                    api_key=settings.DEEPSEEK_API_KEY,
                    base_url=settings.DEEPSEEK_BASE_URL,
                    model=settings.DEEPSEEK_MODEL,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=60,
                )
        except Exception as exc:
            logger.exception(f"LLM 初始化失败: {exc}")
            raise

    @classmethod
    def invoke(cls, prompt: str, temperature: float = 0.2, max_tokens: int = 2048) -> str:
        """便捷的纯文本调用 —— 返回模型纯文本输出。"""
        llm = cls.get_llm(temperature=temperature, max_tokens=max_tokens)
        try:
            resp = llm.invoke(prompt)
            if hasattr(resp, "content"):
                return str(resp.content).strip()
            return str(resp).strip()
        except Exception as exc:
            logger.exception(f"LLM invoke 失败: {exc}")
            raise
