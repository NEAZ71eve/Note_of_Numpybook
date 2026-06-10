from sqlalchemy import Column, BigInteger, String, Text, Integer, DateTime
from sqlalchemy.sql import func

from app.core.database import Base


class InterviewSession(Base):
    __tablename__ = "interview_session"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    position_name = Column(String(100))
    mode = Column(String(20), default="normal")
    start_time = Column(DateTime, server_default=func.now())
    end_time = Column(DateTime, nullable=True)


class InterviewMessage(Base):
    __tablename__ = "interview_message"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text)
    stage = Column(String(50))
    create_time = Column(DateTime, server_default=func.now())


class InterviewReport(Base):
    __tablename__ = "interview_report"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, nullable=False, index=True)
    tech_score = Column(Integer, default=0)
    project_score = Column(Integer, default=0)
    express_score = Column(Integer, default=0)
    total_score = Column(Integer, default=0)
    report_content = Column(Text)
    create_time = Column(DateTime, server_default=func.now())
