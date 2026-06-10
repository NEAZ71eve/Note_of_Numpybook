"""Interview Evaluation Agent —— 自动生成多维打分 + 复盘报告。"""
import logging
from typing import Dict, Any

from app.core.prompt import chat_with_llm, extract_json_block

logger = logging.getLogger(__name__)

EVAL_SYSTEM_PROMPT = """你是一位资深的面试复盘专家，擅长从完整面试 transcript 中挖掘候选人亮点与薄弱点。
请输出结构化 JSON（只输出 JSON，不要其他文字）：
{
  "tech_score": 0-100,
  "project_score": 0-100,
  "express_score": 0-100,
  "strengths": ["亮点1", "亮点2", ...],
  "weak_points": ["薄弱点1", "薄弱点2", ...],
  "suggestions": ["建议1", "建议2", ...],
  "summary": "200字内的简要面试结论"
}
评分说明：
- tech_score：技术掌握程度（大数据组件、SQL、数仓理论）；
- project_score：项目表达能力（逻辑、细节、落地认知）；
- express_score：综合素质（沟通、临场反应、结构化表达）。
weak_points 与 suggestions 必须具体到某个知识点或问题环节，不要泛泛而谈。"""


def evaluate_interview(position_name: str, jd_text: str, resume_text: str, transcript: str) -> Dict[str, Any]:
    user_prompt = (
        f"【岗位】{position_name}\n\n"
        f"【JD 摘要】\n{jd_text.strip()[:800]}\n\n"
        f"【候选人简历】\n{resume_text.strip()[:1500]}\n\n"
        f"【完整面试 transcript】\n{transcript.strip()[:6000]}\n\n"
        "请输出结构化 JSON 复盘报告。"
    )

    raw = chat_with_llm(EVAL_SYSTEM_PROMPT, user_prompt, temperature=0.1, max_tokens=2000)
    parsed = extract_json_block(raw)

    if parsed is None:
        logger.warning("面试评测 JSON 解析失败，走兜底")
        parsed = {
            "tech_score": 70,
            "project_score": 70,
            "express_score": 70,
            "strengths": ["整体回答流畅"],
            "weak_points": ["缺少具体数字支撑", "部分技术细节表达不清晰"],
            "suggestions": ["下次面试前把每个项目的关键数字（数据量、耗时、提升率）准备好"],
            "summary": "整体表现合格，需要在技术深度与项目量化上进一步打磨。",
        }

    tech_score = max(0, min(100, int(parsed.get("tech_score", 70))))
    project_score = max(0, min(100, int(parsed.get("project_score", 70))))
    express_score = max(0, min(100, int(parsed.get("express_score", 70))))
    total_score = round((tech_score + project_score + express_score) / 3)

    strengths = [str(x).strip() for x in parsed.get("strengths", []) if str(x).strip()]
    weak_points = [str(x).strip() for x in parsed.get("weak_points", []) if str(x).strip()]
    suggestions = [str(x).strip() for x in parsed.get("suggestions", []) if str(x).strip()]
    summary = str(parsed.get("summary", "")).strip()

    full_report = (
        f"【综合分数】{total_score}/100\n"
        f"  · 技术掌握度: {tech_score}/100\n"
        f"  · 项目表达力: {project_score}/100\n"
        f"  · 综合表达力: {express_score}/100\n\n"
        f"【亮点】\n" + "\n".join([f"  · {x}" for x in strengths]) + "\n\n"
        f"【薄弱点】\n" + "\n".join([f"  · {x}" for x in weak_points]) + "\n\n"
        f"【针对性建议】\n" + "\n".join([f"  · {x}" for x in suggestions]) + "\n\n"
        f"【总结】\n  {summary}\n"
    )

    return {
        "tech_score": tech_score,
        "project_score": project_score,
        "express_score": express_score,
        "total_score": total_score,
        "strengths": strengths,
        "weak_points": weak_points,
        "suggestions": suggestions,
        "summary": summary,
        "full_report": full_report,
    }
