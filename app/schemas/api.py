from typing import List, Optional

from pydantic import BaseModel, Field


class JDAnalysisRequest(BaseModel):
    jd_text: str = Field(..., description="原始岗位 JD 文本")


class JDAnalysisResponse(BaseModel):
    position_name: str
    hard_skills: List[str]
    soft_skills: List[str]
    keywords: List[str]
    focus_points: List[str]
    raw_json: dict


class ResumeGenerateRequest(BaseModel):
    user_raw_experience: str = Field(..., description="用户原始经历文本")
    jd_text: str = Field(..., description="岗位 JD 文本")
    position_name: Optional[str] = None


class ResumeGenerateResponse(BaseModel):
    optimized_resume: str
    score: int
    review: str
    iteration: int


class ResumeReviewRequest(BaseModel):
    resume_text: str
    jd_text: str


class ResumeReviewResponse(BaseModel):
    score: int
    keyword_match_score: int
    quantify_score: int
    tech_fit_score: int
    format_score: int
    weak_points: List[str]
    suggestions: List[str]


class InterviewStartRequest(BaseModel):
    position_name: str
    jd_text: str
    resume_text: str
    mode: str = Field(default="normal", description="normal / pressure")


class InterviewMessageRequest(BaseModel):
    session_id: int
    user_input: str


class InterviewReportResponse(BaseModel):
    session_id: int
    tech_score: int
    project_score: int
    express_score: int
    total_score: int
    strengths: List[str]
    weak_points: List[str]
    suggestions: List[str]
    full_report: str


class WorkflowRunRequest(BaseModel):
    username: str = Field(default="demo_user")
    jd_text: str
    user_raw_experience: str
    position_name: Optional[str] = None
    run_interview: bool = Field(default=True, description="是否跑完简历流程后进入模拟面试")


class WorkflowRunResponse(BaseModel):
    jd_analysis: dict
    optimized_resume: str
    resume_score: int
    resume_review: str
    iteration: int
    interview_session_id: Optional[int] = None
    interview_report: Optional[dict] = None
    final_report: str
