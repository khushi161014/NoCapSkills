from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import StudentProfile
from app.schemas import AnalysisResponse
from app.services.gap_analyzer import analyze_all_roles
from app.services.matcher import SemanticSkillMatcher
from app.services.normalizer import SkillNormalizer

router = APIRouter(prefix="/api/analyze", tags=["Skill-Gap Analysis"])


@router.get("/{student_id}", response_model=AnalysisResponse)
def analyze_student(
    student_id: int,
    request: Request,
    role_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    student = db.get(StudentProfile, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")

    normalizer = getattr(request.app.state, "normalizer", None) or SkillNormalizer.from_db(db)
    matcher = getattr(request.app.state, "matcher", None) or SemanticSkillMatcher(list(normalizer.skills.values()))

    return analyze_all_roles(
        db=db,
        student=student,
        normalizer=normalizer,
        matcher=matcher,
        selected_role_id=role_id,
    )
