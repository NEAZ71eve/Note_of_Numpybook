"""JD Analysis Agent —— 把自然语言 JD 解析为结构化 JSON 画像。"""
import logging
from typing import Dict, Any

from app.core.prompt import chat_with_llm, extract_json_block

logger = logging.getLogger(__name__)

JD_SYSTEM_PROMPT = """你是一位资深互联网大数据岗位 JD 分析师。请把用户输入的岗位招聘要求解析成结构化 JSON。
严格遵守以下字段，输出 ```json ... ```：
{
  "position_name": "岗位名称（简短，如：数据开发实习生）",
  "hard_skills": ["SQL", "Hive", "Spark", "..."],
  "soft_skills": ["逻辑思维", "团队协作", "..."],
  "keywords": ["分层建模", "实时计算", "..."],
  "focus_points": ["考察点1", "考察点2", "..."]
}
要求：
1) hard_skills 只提取技术栈关键词；
2) keywords 提取业务/场景关键词；
3) focus_points 提炼这个岗位考察的重点（技术或能力维度）；
4) 不要写任何额外解释文字。"""


def analyze_jd(jd_text: str) -> Dict[str, Any]:
    if not jd_text or not jd_text.strip():
        return {
            "position_name": "未知岗位",
            "hard_skills": [],
            "soft_skills": [],
            "keywords": [],
            "focus_points": [],
        }

    user_prompt = f"【JD 原文】\n{jd_text.strip()}\n\n请按要求解析为 JSON。"
    raw = chat_with_llm(JD_SYSTEM_PROMPT, user_prompt, temperature=0.1, max_tokens=1200)
    parsed = extract_json_block(raw)

    if parsed is None:
        logger.warning(f"JD 解析失败，回退到启发式提取；原始输出={raw[:200]}")
        words = [w for w in jd_text.replace("\n", " ").split() if 1 < len(w) < 20]
        parsed = {
            "position_name": "数据开发相关岗位",
            "hard_skills": [w for w in words if w.lower() in {"sql","hive","spark","flink","kafka","hadoop","python","java","mysql","redis","clickhouse","mongodb","elasticsearch","docker","linux","k8s","airflow","dolphinscheduler","scala","tableau","superset"}],
            "soft_skills": ["逻辑思维", "团队协作", "沟通表达"],
            "keywords": words[:10],
            "focus_points": ["数仓基础", "SQL 能力", "大数据组件理解"],
        }

    # 字段规范化
    result = {
        "position_name": str(parsed.get("position_name", "数据开发岗位")).strip(),
        "hard_skills": [str(x).strip() for x in parsed.get("hard_skills", []) if str(x).strip()],
        "soft_skills": [str(x).strip() for x in parsed.get("soft_skills", []) if str(x).strip()],
        "keywords": [str(x).strip() for x in parsed.get("keywords", []) if str(x).strip()],
        "focus_points": [str(x).strip() for x in parsed.get("focus_points", []) if str(x).strip()],
    }
    return result
