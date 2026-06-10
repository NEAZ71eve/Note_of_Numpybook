"""Resume Review Agent —— 对简历做多维度量化打分 + 问题诊断。"""
import logging
from typing import Dict, Any

from app.core.prompt import chat_with_llm, extract_json_block

logger = logging.getLogger(__name__)

REVIEW_SYSTEM_PROMPT = """你是一位严格的互联网大厂简历评审官（数据/大数据方向）。
请基于以下四个维度给简历打分（满分 100），并输出结构化 JSON：
{
  "keyword_match_score": 0-30,
  "quantify_score": 0-25,
  "tech_fit_score": 0-25,
  "format_score": 0-20,
  "weak_points": ["扣分点1", "扣分点2", "..."],
  "suggestions": ["建议1", "建议2", "..."]
}
说明：
- keyword_match_score（30）：JD 硬技能关键词命中数量与分布；
- quantify_score（25）：项目是否量化、是否有明确数字成果；
- tech_fit_score（25）：技术栈与岗位匹配度、表达是否专业；
- format_score（20）：结构是否清晰、有没有一页纸风格、语句通顺；
- weak_points 列出具体扣分的片段，不要笼统；
- suggestions 给出逐段可落地改写方向。
只输出 JSON，不要写额外文字。"""


def review_resume(resume_text: str, jd_text: str, jd_analysis: Dict[str, Any]) -> Dict[str, Any]:
    user_prompt = (
        f"【岗位方向】{jd_analysis.get('position_name','')}\n"
        f"【JD 硬技能】{', '.join(jd_analysis.get('hard_skills',[]))}\n"
        f"【JD 关键词】{', '.join(jd_analysis.get('keywords',[]))}\n\n"
        f"【待评审简历】\n{resume_text.strip()[:2500]}\n\n"
        f"【JD 原文参考】\n{jd_text.strip()[:800]}\n\n"
        "请输出评分 JSON。"
    )

    raw = chat_with_llm(REVIEW_SYSTEM_PROMPT, user_prompt, temperature=0.0, max_tokens=1500)
    parsed = extract_json_block(raw)

    if parsed is None:
        logger.warning("简历评测 JSON 解析失败，走兜底评分")
        parsed = {
            "keyword_match_score": 18,
            "quantify_score": 12,
            "tech_fit_score": 15,
            "format_score": 12,
            "weak_points": ["模型解析失败，建议复核简历结构"],
            "suggestions": ["重新提交简历再试一次，或检查简历是否为纯文本"],
        }

    try:
        keyword_match_score = max(0, min(30, int(parsed.get("keyword_match_score", 0))))
        quantify_score = max(0, min(25, int(parsed.get("quantify_score", 0))))
        tech_fit_score = max(0, min(25, int(parsed.get("tech_fit_score", 0))))
        format_score = max(0, min(20, int(parsed.get("format_score", 0))))
    except Exception:
        keyword_match_score, quantify_score, tech_fit_score, format_score = 18, 12, 15, 12

    total = keyword_match_score + quantify_score + tech_fit_score + format_score
    weak_points = [str(x).strip() for x in parsed.get("weak_points", []) if str(x).strip()]
    suggestions = [str(x).strip() for x in parsed.get("suggestions", []) if str(x).strip()]

    review_text = (
        f"【综合评分】{total}/100\n"
        f"  - JD 关键词匹配: {keyword_match_score}/30\n"
        f"  - 项目量化成果: {quantify_score}/25\n"
        f"  - 岗位技术贴合: {tech_fit_score}/25\n"
        f"  - 语句逻辑排版: {format_score}/20\n\n"
        f"【扣分点】\n" + "\n".join([f"  · {x}" for x in weak_points]) + "\n\n"
        f"【优化建议】\n" + "\n".join([f"  · {x}" for x in suggestions])
    )

    return {
        "score": total,
        "keyword_match_score": keyword_match_score,
        "quantify_score": quantify_score,
        "tech_fit_score": tech_fit_score,
        "format_score": format_score,
        "weak_points": weak_points,
        "suggestions": suggestions,
        "review_text": review_text,
    }
