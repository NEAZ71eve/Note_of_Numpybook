"""ResumeCopilot 主工作流：
节点：analyze_jd → generate_resume → review_resume → (条件分支: score ≥ threshold ?)
       → [若是] → interview_flow（模拟面试） → eval_interview → generate_final_report
       → [若否] → optimize_resume（循环，最多 MAX_ITERATIONS）
使用 LangGraph 做编排 —— 体现“不是线性脚本、有状态管理、可分支/循环”的 Agent 特性。"""
import logging
import time
from typing import Dict, Any, Optional, List

from langgraph.graph import StateGraph, END

from app.config import settings
from app.agents import analyze_jd, generate_resume, review_resume, InterviewAgent, evaluate_interview

logger = logging.getLogger(__name__)


# ---------- 全局状态 ----------
class ResumeCopilotState(Dict[str, Any]):
    """LangGraph 使用 dict 作为状态载体，这里仅作语义标注。
    字段：
      - username: str
      - position_name: str
      - jd_text: str
      - user_raw_experience: str
      - jd_analysis: dict
      - resume_text: str
      - resume_review: dict {score, weak_points, suggestions, review_text}
      - iteration: int
      - run_interview: bool
      - interview_done: bool
      - interview_transcript: str
      - interview_report: dict
      - final_report: str
    """
    pass


DEFAULT_STATE: Dict[str, Any] = {
    "username": "",
    "position_name": "",
    "jd_text": "",
    "user_raw_experience": "",
    "jd_analysis": {},
    "resume_text": "",
    "resume_review": {},
    "iteration": 1,
    "run_interview": True,
    "interview_done": False,
    "interview_transcript": "",
    "interview_report": {},
    "final_report": "",
    "log": [],
}


# ---------- 节点函数 ----------
def _log(state: Dict[str, Any], msg: str) -> None:
    state.setdefault("log", []).append(f"[{time.strftime('%H:%M:%S')}] {msg}")


def node_analyze_jd(state: Dict[str, Any]) -> Dict[str, Any]:
    _log(state, "→ 进入 node_analyze_jd")
    jd = state.get("jd_text", "")
    parsed = analyze_jd(jd)
    state["jd_analysis"] = parsed
    state["position_name"] = parsed.get("position_name") or state.get("position_name") or "数据开发岗位"
    _log(state, f"JD 解析完成，岗位={state['position_name']}")
    return state


def node_generate_resume(state: Dict[str, Any]) -> Dict[str, Any]:
    _log(state, f"→ 进入 node_generate_resume (第 {state.get('iteration',1)} 轮)")
    resume = generate_resume(
        user_raw_experience=state.get("user_raw_experience", ""),
        jd_text=state.get("jd_text", ""),
        jd_analysis=state.get("jd_analysis", {}),
        position=state.get("position_name", ""),
    )
    state["resume_text"] = resume
    _log(state, "简历生成完成")
    return state


def node_review_resume(state: Dict[str, Any]) -> Dict[str, Any]:
    _log(state, "→ 进入 node_review_resume")
    review = review_resume(
        resume_text=state.get("resume_text", ""),
        jd_text=state.get("jd_text", ""),
        jd_analysis=state.get("jd_analysis", {}),
    )
    state["resume_review"] = review
    _log(state, f"简历评测得分: {review['score']}/100")
    return state


def node_optimize_resume(state: Dict[str, Any]) -> Dict[str, Any]:
    """基于 review 的建议再生成一次简历 —— 体现迭代优化回路。"""
    state["iteration"] = int(state.get("iteration", 1)) + 1
    _log(state, f"→ 进入 node_optimize_resume，迭代={state['iteration']}")
    review = state.get("resume_review", {})
    feedback_hints = "\n".join([f"  · {x}" for x in review.get("weak_points", [])][:5])

    revised_experience = (
        f"{state.get('user_raw_experience','')}\n\n"
        f"【上一轮简历扣分反馈】\n{feedback_hints}\n"
        f"【上一轮简历文本，需要针对性优化】\n{state.get('resume_text','')[:2000]}"
    )
    resume = generate_resume(
        user_raw_experience=revised_experience,
        jd_text=state.get("jd_text", ""),
        jd_analysis=state.get("jd_analysis", {}),
        position=state.get("position_name", ""),
    )
    state["resume_text"] = resume
    _log(state, "迭代优化后的简历已生成，准备再次评测")
    return state


def node_interview_flow(state: Dict[str, Any]) -> Dict[str, Any]:
    """简化版端到端面试 —— 走完全部 stage（每 stage 至多 2 轮 QA）。
    在真实场景下，这个节点应由外部 WebSocket 实时驱动；此处为离线演示提供自动模式。"""
    if not state.get("run_interview", True):
        _log(state, "跳过面试流程（run_interview=False）")
        return state

    _log(state, "→ 进入 node_interview_flow（自动模拟面试，每 stage 两轮问答）")
    agent = InterviewAgent(
        position_name=state.get("position_name", ""),
        jd_text=state.get("jd_text", ""),
        resume_text=state.get("resume_text", ""),
        mode="normal",
    )

    question, stage = agent.start()
    _log(state, f"[面试] 阶段={stage}｜面试官: {question[:60]}...")
    # 用 LLM 做“自动候选人”
    from app.core.prompt import chat_with_llm

    for _ in range(18):
        fake_answer = chat_with_llm(
            "你是一位模拟候选人（数据开发方向，有 1 年数仓实习经验）。"
            "请简洁地回答面试官的问题，控制在 3-5 句话。",
            question,
            temperature=0.3,
            max_tokens=400,
        )
        question, stage, finished = agent.reply(fake_answer)
        _log(state, f"[面试] 阶段={stage}｜面试官: {question[:60]}...")
        if finished:
            break

    state["interview_transcript"] = agent.get_transcript()
    state["interview_done"] = True
    _log(state, "面试流程完成，共 " + str(len(agent.history) // 2) + " 轮问答")
    return state


def node_eval_interview(state: Dict[str, Any]) -> Dict[str, Any]:
    if not state.get("interview_done"):
        state["interview_report"] = {"note": "未进行面试，无评测"}
        return state
    _log(state, "→ 进入 node_eval_interview")
    report = evaluate_interview(
        position_name=state.get("position_name", ""),
        jd_text=state.get("jd_text", ""),
        resume_text=state.get("resume_text", ""),
        transcript=state.get("interview_transcript", ""),
    )
    state["interview_report"] = report
    _log(state, f"面试评测完成，综合分={report.get('total_score')}")
    return state


def node_final_report(state: Dict[str, Any]) -> Dict[str, Any]:
    _log(state, "→ 生成最终求职全流程报告")
    review = state.get("resume_review", {}) or {}
    ir = state.get("interview_report", {}) or {}
    lines = [
        "===== ResumeCopilot 求职全流程复盘报告 =====",
        f"候选人: {state.get('username','')}    岗位: {state.get('position_name','')}",
        f"简历优化迭代: {state.get('iteration',1)} 轮",
        "",
        "【简历最终评分】",
        review.get("review_text", "暂无"),
        "",
        "【JD 画像关键词】",
        "  硬技能: " + ", ".join((state.get("jd_analysis",{}) or {}).get("hard_skills", [])),
        "  关键词: " + ", ".join((state.get("jd_analysis",{}) or {}).get("keywords", [])),
        "",
    ]
    if ir and ir.get("full_report"):
        lines.append("【面试评测】")
        lines.append(ir.get("full_report", ""))
    state["final_report"] = "\n".join(lines)
    _log(state, "全流程结束")
    return state


# ---------- 条件边 ----------
def should_run_optimize_or_interview(state: Dict[str, Any]) -> str:
    """简历评分 ≥ 阈值 → 进入面试流程；否则 → 迭代优化；迭代超上限 → 直接进入面试。"""
    score = int((state.get("resume_review", {}) or {}).get("score", 0))
    iteration = int(state.get("iteration", 1))
    threshold = settings.RESUME_SCORE_THRESHOLD
    max_iter = settings.MAX_RESUME_ITERATIONS

    if score >= threshold or iteration >= max_iter:
        _log(state, f"分支决策: score={score}≥{threshold} 或 iteration={iteration}≥{max_iter}，进入面试流程")
        return "to_interview"
    _log(state, f"分支决策: score={score}<{threshold}，进入迭代优化")
    return "to_optimize"


# ---------- 构建 Graph ----------
def build_graph() -> StateGraph:
    workflow = StateGraph(dict)

    workflow.add_node("analyze_jd", node_analyze_jd)
    workflow.add_node("generate_resume", node_generate_resume)
    workflow.add_node("review_resume", node_review_resume)
    workflow.add_node("optimize_resume", node_optimize_resume)
    workflow.add_node("interview_flow", node_interview_flow)
    workflow.add_node("eval_interview", node_eval_interview)
    workflow.add_node("final_report", node_final_report)

    workflow.set_entry_point("analyze_jd")
    workflow.add_edge("analyze_jd", "generate_resume")
    workflow.add_edge("generate_resume", "review_resume")

    # 条件分支：review_resume → (optimize_resume 或 interview_flow)
    workflow.add_conditional_edges(
        "review_resume",
        should_run_optimize_or_interview,
        {"to_optimize": "optimize_resume", "to_interview": "interview_flow"},
    )
    workflow.add_edge("optimize_resume", "review_resume")  # 形成循环

    workflow.add_edge("interview_flow", "eval_interview")
    workflow.add_edge("eval_interview", "final_report")
    workflow.add_edge("final_report", END)

    return workflow.compile()


# ---------- 对外入口 ----------
def run_full_flow(
    username: str,
    jd_text: str,
    user_raw_experience: str,
    position_name: Optional[str] = None,
    run_interview: bool = True,
) -> Dict[str, Any]:
    state: Dict[str, Any] = dict(DEFAULT_STATE)
    state["username"] = username
    state["jd_text"] = jd_text
    state["user_raw_experience"] = user_raw_experience
    state["position_name"] = position_name or ""
    state["run_interview"] = run_interview
    state["log"] = []

    app = build_graph()
    final_state = app.invoke(state)
    return final_state


def get_graph_mermaid() -> str:
    """返回 Mermaid 流程图文本，便于前端/文档可视化。"""
    return (
        "graph TD\n"
        "  A[analyze_jd: 结构化JD画像] --> B[generate_resume: 融合RAG生成简历]\n"
        "  B --> C[review_resume: 多维量化评分]\n"
        "  C --> D{score >= 阈值?}\n"
        "  D -- 否 --> E[optimize_resume: 迭代优化]\n"
        "  E --> C\n"
        "  D -- 是 --> F[interview_flow: 状态机面试]\n"
        "  F --> G[eval_interview: 多维自动评测]\n"
        "  G --> H[final_report: 全流程复盘]\n"
        "  H --> I((END))\n"
    )
