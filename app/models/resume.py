from sqlalchemy import Column, BigInteger, String, Text, Integer, DateTime
from sqlalchemy.sql import func

from app.core.database import Base


class Resume(Base):
    __tablename__ = "resume"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    position_name = Column(String(100))
    jd_text = Column(Text)
    resume_text = Column(Text)
    score = Column(Integer, default=0)
    review = Column(Text)
    iteration = Column(Integer, default=1)
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())
