"""Interview Agent —— 基于状态机驱动的模拟面试。
固定流程（stage）：
  opening → self_intro → project_deep → tech_quiz → scenario → behavior → ask_back → closing
每个 stage 内部：根据 RAG 题库 + 对话上下文 + 用户回答，动态决定下一个问题或追问。"""
import logging
from typing import Dict, List, Any, Optional, Tuple

from app.core.prompt import chat_with_history
from app.rag.store import RAGStore

logger = logging.getLogger(__name__)

STAGES: List[str] = [
    "opening",      # 开场问候
    "self_intro",   # 自我介绍
    "project_deep", # 项目深挖
    "tech_quiz",    # 八股/技术题
    "scenario",     # 场景实操
    "behavior",     # 行为面试
    "ask_back",     # 反问环节
    "closing",      # 结束
]

STAGE_DESC_CN = {
    "opening": "开场问候",
    "self_intro": "自我介绍",
    "project_deep": "项目深挖",
    "tech_quiz": "技术八股",
    "scenario": "场景实操",
    "behavior": "行为面试",
    "ask_back": "候选人反问",
    "closing": "面试结束",
}

SYSTEM_PROMPT_NORMAL = """你是一位资深的互联网大数据团队面试官，风格专业、友善、循序渐进。
你的任务是基于岗位 JD、候选人简历、以及 RAG 检索到的面试题库，进行一场结构清晰的模拟面试。
要求：
1) 每个阶段只问一个问题，由浅入深；
2) 对候选人回答中的亮点可以简短肯定，对欠缺点可以追问（不超过 2 次追问/阶段）；
3) 保持对话自然，不要一次性输出一大段；
4) 你是面试官，不是答题者，不要替候选人回答。"""

SYSTEM_PROMPT_PRESSURE = """你是一位压力面风格的面试官：语气偏锋利，关注细节与深度，经常打断式追问。
目标是模拟高压面试场景，考察候选人在压力下的思考与表达。
规则：
1) 问题偏硬核、偏向底层原理；
2) 回答不清晰时持续追问，不回避尖锐问题；
3) 不要机械问候，直接进入主题。"""


class InterviewAgent:
    def __init__(self, position_name: str, jd_text: str, resume_text: str, mode: str = "normal"):
        self.position_name = position_name or "数据开发岗位"
        self.jd_text = jd_text
        self.resume_text = resume_text
        self.mode = mode if mode in {"normal", "pressure"} else "normal"
        self.stage_index = 0
        self.history: List[Dict[str, str]] = []
        self.follow_up_in_stage = 0
        self._stage_questions_asked = 0

    # ------- 状态机 -------
    @property
    def current_stage(self) -> str:
        return STAGES[self.stage_index] if self.stage_index < len(STAGES) else "closing"

    @property
    def is_finished(self) -> bool:
        return self.stage_index >= len(STAGES) - 1 and self.current_stage == "closing" and self._stage_questions_asked >= 1

    def next_stage(self):
        if self.stage_index < len(STAGES) - 1:
            self.stage_index += 1
            self.follow_up_in_stage = 0
            self._stage_questions_asked = 0

    # ------- RAG 召回 -------
    def _retrieve_context(self) -> str:
        """按当前 stage 选择检索策略并拼到上下文中。"""
        stage = self.current_stage
        query = f"{self.position_name} {STAGE_DESC_CN[stage]} 面试题"
        if stage in {"tech_quiz", "scenario"}:
            cat = "SQL" if stage == "tech_quiz" else "故障排查"
            hits = RAGStore.query_interview_questions(query=query, category=cat, k=2)
        elif stage == "behavior":
            hits = RAGStore.query_interview_questions(query=query, category="行为面试", k=2)
        elif stage == "project_deep":
            hits = RAGStore.query_resume_samples(query=self.position_name, k=1)
        else:
            hits = []
        if hits:
            return "\n\n".join([f"【参考题 {i+1}】\n{x}" for i, x in enumerate(hits)])
        return "（无检索到参考题，基于 JD/简历自由出题）"

    # ------- 生成问题 -------
    def _build_user_prompt(self) -> str:
        context = self._retrieve_context()
        return (
            f"【岗位名称】{self.position_name}\n"
            f"【当前阶段】{STAGE_DESC_CN[self.current_stage]}（{self.current_stage}）\n\n"
            f"【JD 原文】\n{self.jd_text.strip()[:1000]}\n\n"
            f"【候选人简历】\n{self.resume_text.strip()[:2000]}\n\n"
            f"【RAG 检索参考题/案例】\n{context}\n\n"
            "请基于以上信息，输出一句面试官当前阶段要说的话（问题/问候/结束语）。只输出一句话，不要写前缀。"
        )

    def start(self) -> Tuple[str, str]:
        """启动面试 —— 返回（面试官首句话，当前 stage）。"""
        system = SYSTEM_PROMPT_PRESSURE if self.mode == "pressure" else SYSTEM_PROMPT_NORMAL
        user_prompt = self._build_user_prompt()
        question = chat_with_history(system, self.history, user_prompt, temperature=0.4)
        self.history.append({"role": "assistant", "content": question})
        self._stage_questions_asked += 1
        return question, self.current_stage

    def reply(self, user_input: str) -> Tuple[str, str, bool]:
        """候选人输入回答 → 返回（面试官下一句话，当前 stage，是否即将结束）。
        规则：
          · 每个 stage 至多 1 主问题 + 2 次追问；
          · 达到上限后自动进入下一 stage；
          · closing 阶段结束后 is_finished=True。"""
        if not user_input or not user_input.strip():
            user_input = "（候选人未作答）"
        self.history.append({"role": "user", "content": user_input})

        # 决策：继续追问 or 进入下一阶段
        should_continue = self.follow_up_in_stage < 2 and self._stage_questions_asked < 3
        if not should_continue and self.current_stage != "closing":
            self.next_stage()

        system = SYSTEM_PROMPT_PRESSURE if self.mode == "pressure" else SYSTEM_PROMPT_NORMAL
        user_prompt = self._build_user_prompt()
        question = chat_with_history(system, self.history, user_prompt, temperature=0.4)
        self.history.append({"role": "assistant", "content": question})
        self.follow_up_in_stage += 1
        self._stage_questions_asked += 1

        if self.current_stage == "closing":
            return question, self.current_stage, True
        return question, self.current_stage, False

    # ------- 复盘用完整上下文 -------
    def get_transcript(self) -> str:
        lines = []
        for m in self.history:
            role = "面试官" if m["role"] == "assistant" else "候选人"
            lines.append(f"{role}: {m['content']}")
        return "\n".join(lines)

    def get_state(self) -> Dict[str, Any]:
        return {
            "stage": self.current_stage,
            "stage_cn": STAGE_DESC_CN.get(self.current_stage, self.current_stage),
            "stage_index": self.stage_index,
            "turns": len(self.history) // 2,
            "mode": self.mode,
        }
