import json
import logging
import re
from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.llm import LLMProvider

logger = logging.getLogger(__name__)


def build_messages(system: str, user: str) -> List[Any]:
    return [SystemMessage(content=system), HumanMessage(content=user)]


def extract_json_block(text: str) -> Optional[Dict[str, Any]]:
    """从 LLM 输出中抽取 JSON 片段 —— 优先 ```json ... ```，其次 {...}，最后全量解析。"""
    if not text:
        return None
    text = text.strip()
    for pattern in (r"```json\s*(\{[\s\S]+?\})\s*```", r"```\s*(\{[\s\S]+?\})\s*```"):
        m = re.search(pattern, text)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                pass
    brace_start, brace_end = text.find("{"), text.rfind("}")
    if brace_start >= 0 and brace_end > brace_start:
        try:
            return json.loads(text[brace_start : brace_end + 1])
        except Exception:
            pass
    try:
        return json.loads(text)
    except Exception:
        return None


def extract_text_block(text: str) -> str:
    """抽取主要文本内容 —— 去掉 markdown code fence。"""
    if not text:
        return ""
    text = text.strip()
    m = re.match(r"```[a-zA-Z]*\s*\n?([\s\S]+?)\s*```$", text)
    if m:
        return m.group(1).strip()
    return text


def chat_with_llm(system_prompt: str, user_prompt: str, temperature: float = 0.2, max_tokens: int = 2048) -> str:
    """标准化调用入口 —— 与 LLM 对话并返回纯文本。"""
    llm = LLMProvider.get_llm(temperature=temperature, max_tokens=max_tokens)
    messages = build_messages(system_prompt, user_prompt)
    try:
        resp = llm.invoke(messages)
        content = getattr(resp, "content", None)
        if content is None:
            content = str(resp)
        return str(content).strip()
    except Exception as exc:
        logger.exception(f"chat_with_llm 失败: {exc}")
        raise


def chat_with_history(
    system_prompt: str,
    history: List[Dict[str, str]],
    new_user_message: str,
    temperature: float = 0.3,
    max_tokens: int = 2048,
) -> str:
    """带历史对话的调用 —— history 形如 [{"role":"user"/"assistant","content":str}]。"""
    llm = LLMProvider.get_llm(temperature=temperature, max_tokens=max_tokens)
    messages: List[Any] = [SystemMessage(content=system_prompt)]
    for msg in history:
        role = str(msg.get("role", "")).lower()
        content = str(msg.get("content", ""))
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant" or role == "ai":
            messages.append(AIMessage(content=content))
    messages.append(HumanMessage(content=new_user_message))
    try:
        resp = llm.invoke(messages)
        content = getattr(resp, "content", None)
        if content is None:
            content = str(resp)
        return str(content).strip()
    except Exception as exc:
        logger.exception(f"chat_with_history 失败: {exc}")
        raise
