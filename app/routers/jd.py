from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.agents import analyze_jd
from app.schemas import JDAnalysisRequest, JDAnalysisResponse

router = APIRouter(prefix="/api/jd", tags=["JD 解析"])


@router.post("/analyze", response_model=JDAnalysisResponse)
def api_analyze_jd(req: JDAnalysisRequest, db: Session = Depends(get_db)):
    result = analyze_jd(req.jd_text)
    return JDAnalysisResponse(
        position_name=result["position_name"],
        hard_skills=result["hard_skills"],
        soft_skills=result["soft_skills"],
        keywords=result["keywords"],
        focus_points=result["focus_points"],
        raw_json=result,
    )
