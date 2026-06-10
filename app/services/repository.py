import logging
from datetime import datetime
from typing import Dict, Any, Optional

from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.resume import Resume as ResumeModel
from app.models.interview import InterviewSession, InterviewMessage, InterviewReport

logger = logging.getLogger(__name__)


# ---------- 简历 ----------
def save_resume(db: Session, user_id: int, position_name: str, jd_text: str,
                resume_text: str, score: int, review: str, iteration: int) -> int:
    row = ResumeModel(
        user_id=user_id,
        position_name=position_name,
        jd_text=jd_text,
        resume_text=resume_text,
        score=score,
        review=review,
        iteration=iteration,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return int(row.id)


def list_resumes(db: Session, user_id: int, limit: int = 20) -> list:
    rows = db.query(ResumeModel).filter(ResumeModel.user_id == user_id).order_by(ResumeModel.id.desc()).limit(limit).all()
    return [
        {"id": r.id, "position_name": r.position_name, "score": r.score,
         "iteration": r.iteration, "create_time": r.create_time.isoformat() if r.create_time else ""}
        for r in rows
    ]


def get_resume(db: Session, resume_id: int) -> Optional[Dict[str, Any]]:
    r = db.query(ResumeModel).filter(ResumeModel.id == resume_id).first()
    if not r:
        return None
    return {
        "id": r.id, "position_name": r.position_name, "jd_text": r.jd_text,
        "resume_text": r.resume_text, "score": r.score, "review": r.review,
        "iteration": r.iteration, "create_time": r.create_time.isoformat() if r.create_time else "",
    }


# ---------- 面试会话 ----------
def create_interview_session(db: Session, user_id: int, position_name: str, mode: str = "normal") -> int:
    row = InterviewSession(user_id=user_id, position_name=position_name, mode=mode, start_time=datetime.utcnow())
    db.add(row)
    db.commit()
    db.refresh(row)
    return int(row.id)


def append_interview_message(db: Session, session_id: int, role: str, content: str, stage: str = "") -> None:
    row = InterviewMessage(session_id=session_id, role=role, content=content, stage=stage)
    db.add(row)
    db.commit()


def close_interview_session(db: Session, session_id: int) -> None:
    row = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if row:
        row.end_time = datetime.utcnow()
        db.commit()


def save_interview_report(db: Session, session_id: int, tech_score: int, project_score: int,
                          express_score: int, total_score: int, report_content: str) -> int:
    row = InterviewReport(
        session_id=session_id,
        tech_score=tech_score, project_score=project_score,
        express_score=express_score, total_score=total_score,
        report_content=report_content,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return int(row.id)


def list_interview_sessions(db: Session, user_id: int, limit: int = 20) -> list:
    rows = db.query(InterviewSession).filter(InterviewSession.user_id == user_id).order_by(InterviewSession.id.desc()).limit(limit).all()
    return [
        {"id": r.id, "position_name": r.position_name, "mode": r.mode,
         "start_time": r.start_time.isoformat() if r.start_time else "",
         "end_time": r.end_time.isoformat() if r.end_time else ""}
        for r in rows
    ]


def get_interview_messages(db: Session, session_id: int) -> list:
    rows = db.query(InterviewMessage).filter(InterviewMessage.session_id == session_id).order_by(InterviewMessage.id).all()
    return [{"role": r.role, "content": r.content, "stage": r.stage,
             "create_time": r.create_time.isoformat() if r.create_time else ""} for r in rows]


def get_interview_report(db: Session, session_id: int) -> Optional[Dict[str, Any]]:
    r = db.query(InterviewReport).filter(InterviewReport.session_id == session_id).order_by(InterviewReport.id.desc()).first()
    if not r:
        return None
    return {
        "id": r.id, "session_id": r.session_id,
        "tech_score": r.tech_score, "project_score": r.project_score,
        "express_score": r.express_score, "total_score": r.total_score,
        "report_content": r.report_content,
    }
