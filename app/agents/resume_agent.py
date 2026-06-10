"""Resume Generation Agent —— 结合 JD 画像 + RAG 简历样本，把新手经历改写为量化的大数据简历。"""
import logging
from typing import Dict, Any

from app.core.prompt import chat_with_llm, extract_text_block
from app.rag.store import RAGStore

logger = logging.getLogger(__name__)

RESUME_SYSTEM_PROMPT = """你是一位资深的互联网大数据岗位简历优化师，擅长把新手泛泛的项目经历改写为贴合数据开发/数仓岗位的量化成果。
改写原则：
1. 关键词对齐：优先融入 JD 画像中的技术栈与业务关键词；
2. 量化成果：用数据规模、时间提升、指标提升等数字替换“参与/负责”等空泛表达；
3. 话术贴合大数据岗位：ODS/DWD/DWS 分层、ETL、数据治理、SQL 优化、Shuffle 调优等；
4. 一页纸校招简历规范：姓名 + 基本信息 + 教育 + 项目经历 2-3 条（每条含职责/技术栈/量化成果）；
5. 输出纯文本简历，使用【】作为段落标题，不要使用 markdown 表格。"""


def generate_resume(user_raw_experience: str, jd_text: str, jd_analysis: Dict[str, Any], position: str = "") -> str:
    # 1) 召回相似岗位的简历样本
    query = f"{position or jd_analysis.get('position_name','')} {' '.join(jd_analysis.get('hard_skills',[]))}"
    samples = RAGStore.query_resume_samples(query=query, position=position or jd_analysis.get("position_name", ""))
    sample_block = "\n\n----------\n\n".join([f"【参考样本 {i+1}】\n{s}" for i, s in enumerate(samples)])

    # 2) 构造 Prompt
    user_prompt = (
        f"【岗位方向】{position or jd_analysis.get('position_name','')}\n"
        f"【JD 画像-硬技能】{', '.join(jd_analysis.get('hard_skills',[]))}\n"
        f"【JD 画像-关键词】{', '.join(jd_analysis.get('keywords',[]))}\n"
        f"【JD 画像-考察重点】{', '.join(jd_analysis.get('focus_points',[]))}\n"
        f"\n【JD 原文参考】\n{jd_text.strip()[:800]}\n\n"
        f"【用户原始经历】\n{user_raw_experience.strip()}\n\n"
        f"【RAG 参考简历样本】\n{sample_block}\n\n"
        "请根据以上信息，为用户生成一份贴合该岗位的一页纸优化版简历。输出纯文本，不要额外说明。"
    )

    raw = chat_with_llm(RESUME_SYSTEM_PROMPT, user_prompt, temperature=0.3, max_tokens=2500)
    return extract_text_block(raw)
