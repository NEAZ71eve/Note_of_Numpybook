from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.agents import analyze_jd, generate_resume, review_resume
from app.schemas import ResumeGenerateRequest, ResumeGenerateResponse, ResumeReviewRequest, ResumeReviewResponse
from app.services import save_resume, list_resumes, get_resume

router = APIRouter(prefix="/api/resume", tags=["简历生成 & 评测"])


@router.post("/generate", response_model=ResumeGenerateResponse)
def api_generate_resume(req: ResumeGenerateRequest, db: Session = Depends(get_db)):
    jd_analysis = analyze_jd(req.jd_text)
    resume = generate_resume(
        user_raw_experience=req.user_raw_experience,
        jd_text=req.jd_text,
        jd_analysis=jd_analysis,
        position=req.position_name or jd_analysis["position_name"],
    )
    review = review_resume(resume_text=resume, jd_text=req.jd_text, jd_analysis=jd_analysis)
    save_resume(
        db=db, user_id=0, position_name=req.position_name or jd_analysis["position_name"],
        jd_text=req.jd_text, resume_text=resume,
        score=review["score"], review=review["review_text"], iteration=1,
    )
    return ResumeGenerateResponse(optimized_resume=resume, score=review["score"],
                                review=review["review_text"], iteration=1)


@router.post("/review", response_model=ResumeReviewResponse)
def api_review_resume(req: ResumeReviewRequest, db: Session = Depends(get_db)):
    jd_analysis = analyze_jd(req.jd_text)
    review = review_resume(req.resume_text, req.jd_text, jd_analysis)
    return ResumeReviewResponse(
        score=review["score"],
        keyword_match_score=review["keyword_match_score"],
        quantify_score=review["quantify_score"],
        tech_fit_score=review["tech_fit_score"],
        format_score=review["format_score"],
        weak_points=review["weak_points"],
        suggestions=review["suggestions"],
    )


@router.get("/list")
def api_list_resumes(user_id: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    return list_resumes(db, user_id=user_id, limit=limit)


@router.get("/{resume_id}")
def api_get_resume(resume_id: int, db: Session = Depends(get_db)):
    data = get_resume(db, resume_id)
    if not data:
        raise HTTPException(status_code=404, detail="resume not found")
    return data
