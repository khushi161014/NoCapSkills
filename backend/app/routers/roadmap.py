from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import IndustryRole, RoadmapProgress, StudentProfile, StudentSkill
from app.schemas import ProgressUpdateRequest, RoadmapResponse
from app.services.matcher import SemanticSkillMatcher
from app.services.normalizer import SkillNormalizer
from app.services.roadmap_engine import generate_roadmap

router = APIRouter(prefix="/api", tags=["Roadmap & Progress"])


@router.get("/roadmap/{student_id}/{role_id}", response_model=RoadmapResponse)
def get_roadmap(student_id: int, role_id: str, request: Request, db: Session = Depends(get_db)):
    student = db.get(StudentProfile, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")
    role = db.get(IndustryRole, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Industry role not found")

    normalizer = getattr(request.app.state, "normalizer", None) or SkillNormalizer.from_db(db)
    matcher = getattr(request.app.state, "matcher", None) or SemanticSkillMatcher(list(normalizer.skills.values()))

    return generate_roadmap(db=db, student=student, role=role, normalizer=normalizer, matcher=matcher)


@router.post("/progress", response_model=RoadmapResponse)
def update_progress(payload: ProgressUpdateRequest, request: Request, db: Session = Depends(get_db)):
    student = db.get(StudentProfile, payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")
    role = db.get(IndustryRole, payload.role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Industry role not found")

    record = (
        db.query(RoadmapProgress)
        .filter(
            RoadmapProgress.student_id == payload.student_id,
            RoadmapProgress.role_id == payload.role_id,
            RoadmapProgress.item_type == payload.item_type,
            RoadmapProgress.item_id == payload.item_id,
        )
        .first()
    )
    if record:
        record.status = payload.status
    else:
        record = RoadmapProgress(
            student_id=payload.student_id,
            role_id=payload.role_id,
            item_type=payload.item_type,
            item_id=payload.item_id,
            phase="Tracked",
            status=payload.status,
        )
        db.add(record)

    # Keep confirmed StudentSkill profile synchronized when a roadmap skill is completed or unchecked
    if payload.item_type == "skill":
        existing_skill = (
            db.query(StudentSkill)
            .filter(StudentSkill.student_id == payload.student_id, StudentSkill.skill_id == payload.item_id)
            .first()
        )
        if payload.status == "completed" and not existing_skill:
            db.add(
                StudentSkill(
                    student_id=payload.student_id,
                    skill_id=payload.item_id,
                    proficiency="beginner",
                    source="roadmap_completed",
                    evidence=f"Completed via {role.title} roadmap",
                    confidence=1.0,
                    confirmed=True,
                )
            )
        elif payload.status != "completed" and existing_skill and existing_skill.source == "roadmap_completed":
            db.delete(existing_skill)

    db.commit()
    db.refresh(student)

    normalizer = getattr(request.app.state, "normalizer", None) or SkillNormalizer.from_db(db)
    matcher = getattr(request.app.state, "matcher", None) or SemanticSkillMatcher(list(normalizer.skills.values()))
    return generate_roadmap(db=db, student=student, role=role, normalizer=normalizer, matcher=matcher)
