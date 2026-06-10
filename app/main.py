import json
import logging
import asyncio
from typing import Dict, Optional

import uvicorn
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.core.database import get_db, engine, Base
from app.routers import jd, resume_api
from app.agents import InterviewAgent, evaluate_interview, analyze_jd, generate_resume, review_resume
from app.workflow import run_full_flow, get_graph_mermaid
from app.rag.seed_data import seed_knowledge_base
from app.rag.store import RAGStore
from app.services import (
    create_interview_session, append_interview_message,
    close_interview_session, save_interview_report,
    list_interview_sessions, get_interview_messages, get_interview_report,
    save_resume,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
logger = logging.getLogger("resumecopilot")

app = FastAPI(
    title="ResumeCopilot: 基于 Agent Workflow + RAG 的智能求职辅助平台",
    version="1.0.0",
    description="面向数据开发 / 大数据 / AI 方向求职者的自动化求职辅助系统。",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册子路由
app.include_router(jd.router)
app.include_router(resume_api.router)


# ---------- 启动时 ----------
@app.on_event("startup")
def on_startup():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("MySQL 表结构已同步")
    except Exception as exc:
        logger.warning(f"MySQL 表同步跳过（可能未启动数据库）: {exc}")

    try:
        result = seed_knowledge_base(force=False)
        logger.info(f"RAG 知识库初始化: {result}")
    except Exception as exc:
        logger.warning(f"RAG 知识库初始化跳过: {exc}")


# ---------- 健康检查 & 元信息 ----------
@app.get("/health")
def health():
    return {"status": "ok", "env": settings.APP_ENV, "llm_provider": settings.LLM_PROVIDER}


@app.get("/api/info")
def api_info():
    counts = {"resume_samples": 0, "interview_questions": 0}
    try:
        counts = RAGStore.count()
    except Exception:
        pass
    return {
        "name": "ResumeCopilot",
        "version": "1.0.0",
        "rag_counts": counts,
        "score_threshold": settings.RESUME_SCORE_THRESHOLD,
        "max_iterations": settings.MAX_RESUME_ITERATIONS,
        "graph": get_graph_mermaid(),
    }


# ---------- 端到端工作流 ----------
class WorkflowRunRequest(BaseModel):
    username: str = "demo_user"
    jd_text: str
    user_raw_experience: str
    position_name: Optional[str] = None
    run_interview: bool = True


@app.post("/api/workflow/run")
def api_workflow_run(req: WorkflowRunRequest, db: Session = Depends(get_db)):
    final_state = run_full_flow(
        username=req.username,
        jd_text=req.jd_text,
        user_raw_experience=req.user_raw_experience,
        position_name=req.position_name,
        run_interview=req.run_interview,
    )

    # 落地数据库
    review = final_state.get("resume_review", {}) or {}
    resume_id = save_resume(
        db=db, user_id=0,
        position_name=final_state.get("position_name", ""),
        jd_text=req.jd_text,
        resume_text=final_state.get("resume_text", ""),
        score=review.get("score", 0),
        review=review.get("review_text", ""),
        iteration=final_state.get("iteration", 1),
    )

    session_id = None
    if final_state.get("interview_done"):
        ir = final_state.get("interview_report", {}) or {}
        session_id = create_interview_session(
            db, user_id=0, position_name=final_state.get("position_name", ""), mode="normal",
        )
        # 把 transcript 按行拆成 message（简化版）
        for line in (final_state.get("interview_transcript", "") or "").split("\n"):
            line = line.strip()
            if line.startswith("面试官:"):
                append_interview_message(db, session_id, "assistant", line[4:].strip(), "auto")
            elif line.startswith("候选人:"):
                append_interview_message(db, session_id, "user", line[4:].strip(), "auto")
        save_interview_report(
            db, session_id,
            ir.get("tech_score", 0), ir.get("project_score", 0),
            ir.get("express_score", 0), ir.get("total_score", 0),
            ir.get("full_report", ""),
        )

    return {
        "resume_id": resume_id,
        "position_name": final_state.get("position_name", ""),
        "jd_analysis": final_state.get("jd_analysis", {}),
        "resume_text": final_state.get("resume_text", ""),
        "resume_score": review.get("score", 0),
        "resume_review": review.get("review_text", ""),
        "iteration": final_state.get("iteration", 1),
        "interview_session_id": session_id,
        "interview_report": final_state.get("interview_report", {}),
        "final_report": final_state.get("final_report", ""),
        "log": final_state.get("log", []),
    }


# ---------- 模拟面试：WebSocket 实时对话 ----------
class InterviewSessionsManager:
    """内存里保存的 InterviewAgent（按 session_id 索引）。
    生产环境可替换为 Redis 会话缓存。"""
    def __init__(self):
        self._agents: Dict[int, InterviewAgent] = {}

    def get(self, session_id: int) -> Optional[InterviewAgent]:
        return self._agents.get(session_id)

    def set(self, session_id: int, agent: InterviewAgent) -> None:
        self._agents[session_id] = agent

    def remove(self, session_id: int) -> None:
        self._agents.pop(session_id, None)


manager = InterviewSessionsManager()


@app.websocket("/ws/interview")
async def ws_interview(websocket: WebSocket):
    """协议：
    客户端发送 JSON:
      { "type": "start", "position_name": "...", "jd_text": "...", "resume_text": "...", "mode": "normal/pressure" }
      { "type": "answer", "session_id": 123, "content": "回答..." }
      { "type": "close", "session_id": 123 }
    服务端返回 JSON:
      { "type": "question", "session_id": 123, "stage": "...", "content": "..." }
      { "type": "report", "session_id": 123, "report": {...} }
      { "type": "error", "message": "..." }
    """
    await websocket.accept()
    db_gen = get_db()
    db = next(db_gen)

    try:
        while True:
            try:
                raw = await websocket.receive_text()
            except WebSocketDisconnect:
                break
            try:
                msg = json.loads(raw)
            except Exception:
                await websocket.send_json({"type": "error", "message": "invalid json"})
                continue

            msg_type = msg.get("type")

            if msg_type == "start":
                position_name = str(msg.get("position_name", "数据开发岗位"))
                jd_text = str(msg.get("jd_text", ""))
                resume_text = str(msg.get("resume_text", ""))
                mode = str(msg.get("mode", "normal"))

                # 走 JD 解析 + 简历生成（一次快速生成用于后续面试参考）
                try:
                    jd_analysis = analyze_jd(jd_text)
                    if not resume_text.strip():
                        resume_text = generate_resume(
                            user_raw_experience="临时占位经历",
                            jd_text=jd_text, jd_analysis=jd_analysis, position=position_name,
                        )
                except Exception as exc:
                    logger.warning(f"简历预处理失败（不阻塞面试）: {exc}")

                session_id = create_interview_session(db, user_id=0, position_name=position_name, mode=mode)
                agent = InterviewAgent(position_name=position_name, jd_text=jd_text,
                                        resume_text=resume_text, mode=mode)
                manager.set(session_id, agent)

                question, stage = agent.start()
                append_interview_message(db, session_id, "assistant", question, stage)
                await websocket.send_json({
                    "type": "question", "session_id": session_id,
                    "stage": stage, "content": question,
                })

            elif msg_type == "answer":
                session_id = int(msg.get("session_id", 0))
                content = str(msg.get("content", ""))
                agent = manager.get(session_id)
                if not agent:
                    await websocket.send_json({"type": "error", "message": "session not found"})
                    continue

                append_interview_message(db, session_id, "user", content, agent.current_stage)
                question, stage, finished = agent.reply(content)
                append_interview_message(db, session_id, "assistant", question, stage)
                await websocket.send_json({
                    "type": "question", "session_id": session_id,
                    "stage": stage, "finished": finished, "content": question,
                })

                if finished:
                    report = evaluate_interview(
                        position_name=agent.position_name,
                        jd_text=agent.jd_text,
                        resume_text=agent.resume_text,
                        transcript=agent.get_transcript(),
                    )
                    close_interview_session(db, session_id)
                    save_interview_report(
                        db, session_id,
                        report["tech_score"], report["project_score"],
                        report["express_score"], report["total_score"],
                        report["full_report"],
                    )
                    manager.remove(session_id)
                    await websocket.send_json({"type": "report", "session_id": session_id, "report": report})

            elif msg_type == "close":
                session_id = int(msg.get("session_id", 0))
                agent = manager.get(session_id)
                if agent:
                    report = evaluate_interview(
                        position_name=agent.position_name,
                        jd_text=agent.jd_text,
                        resume_text=agent.resume_text,
                        transcript=agent.get_transcript(),
                    )
                    close_interview_session(db, session_id)
                    save_interview_report(
                        db, session_id,
                        report["tech_score"], report["project_score"],
                        report["express_score"], report["total_score"],
                        report["full_report"],
                    )
                    manager.remove(session_id)
                    await websocket.send_json({"type": "report", "session_id": session_id, "report": report})
                await websocket.send_json({"type": "bye"})
                break
            else:
                await websocket.send_json({"type": "error", "message": f"unknown type: {msg_type}"})

    except Exception as exc:
        logger.exception(f"WebSocket 异常: {exc}")
        try:
            await websocket.send_json({"type": "error", "message": str(exc)})
        except Exception:
            pass
    finally:
        try:
            db_gen.close()
        except Exception:
            pass
        try:
            await websocket.close()
        except Exception:
            pass


# ---------- 面试记录查询 ----------
@app.get("/api/interview/list")
def api_interview_list(user_id: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    return list_interview_sessions(db, user_id=user_id, limit=limit)


@app.get("/api/interview/{session_id}/messages")
def api_interview_messages(session_id: int, db: Session = Depends(get_db)):
    return get_interview_messages(db, session_id)


@app.get("/api/interview/{session_id}/report")
def api_interview_report(session_id: int, db: Session = Depends(get_db)):
    report = get_interview_report(db, session_id)
    if not report:
        raise HTTPException(status_code=404, detail="report not found")
    return report


# ---------- RAG 知识库 ----------
@app.post("/api/rag/seed")
def api_rag_seed(force: bool = False):
    return seed_knowledge_base(force=force)


@app.get("/api/rag/count")
def api_rag_count():
    return RAGStore.count()


if __name__ == "__main__":
    uvicorn.run("app.main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=settings.APP_ENV == "development")
