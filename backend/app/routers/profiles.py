import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Skill, StudentProfile, StudentSkill
from app.schemas import SkillOut, StudentProfileCreate, StudentProfileOut, StudentSkillOut

router = APIRouter(prefix="/api", tags=["Profiles & Taxonomy"])


def _serialize_profile(student: StudentProfile) -> StudentProfileOut:
    skills_out = [
        StudentSkillOut(
            skill_id=s.skill_id,
            skill_name=s.skill.name,
            category=s.skill.category,
            proficiency=s.proficiency,
            source=s.source,
            evidence=s.evidence,
            confidence=s.confidence,
            confirmed=s.confirmed,
        )
        for s in student.skills
        if s.skill is not None
    ]
    return StudentProfileOut(
        id=student.id,
        full_name=student.full_name,
        email=student.email,
        degree=student.degree,
        branch=student.branch,
        semester=student.semester,
        cgpa=student.cgpa,
        interests=json.loads(student.interests_json or "[]"),
        preferred_domains=json.loads(student.preferred_domains_json or "[]"),
        target_role_id=student.target_role_id,
        certifications=json.loads(student.certifications_json or "[]"),
        projects_summary=student.projects_summary,
        skills=skills_out,
    )


@router.get("/skills", response_model=list[SkillOut])
def list_taxonomy_skills(db: Session = Depends(get_db)):
    rows = db.query(Skill).order_by(Skill.category, Skill.name).all()
    return [
        SkillOut(
            id=r.id,
            name=r.name,
            category=r.category,
            aliases=json.loads(r.aliases_json or "[]"),
            prerequisites=json.loads(r.prerequisites_json or "[]"),
            description=r.description,
        )
        for r in rows
    ]


@router.post("/profiles", response_model=StudentProfileOut)
def create_or_update_profile(payload: StudentProfileCreate, db: Session = Depends(get_db)):
    valid_skill_ids = {row[0] for row in db.query(Skill.id).all()}
    for sk in payload.skills:
        if sk.skill_id not in valid_skill_ids:
            raise HTTPException(status_code=400, detail=f"Unknown skill_id: {sk.skill_id}")

    student = StudentProfile(
        full_name=payload.full_name,
        email=payload.email,
        degree=payload.degree,
        branch=payload.branch,
        semester=payload.semester,
        cgpa=payload.cgpa,
        interests_json=json.dumps(payload.interests),
        preferred_domains_json=json.dumps(payload.preferred_domains),
        target_role_id=payload.target_role_id,
        certifications_json=json.dumps(payload.certifications),
        projects_summary=payload.projects_summary,
        raw_resume_text=payload.raw_resume_text,
    )
    db.add(student)
    db.flush()

    seen_skills: set[str] = set()
    for sk in payload.skills:
        if sk.skill_id in seen_skills:
            continue
        seen_skills.add(sk.skill_id)
        db.add(
            StudentSkill(
                student_id=student.id,
                skill_id=sk.skill_id,
                proficiency=sk.proficiency,
                source=sk.source,
                evidence=sk.evidence,
                confidence=sk.confidence,
                confirmed=sk.confirmed,
            )
        )

    db.commit()
    db.refresh(student)
    return _serialize_profile(student)


@router.get("/profiles/{student_id}", response_model=StudentProfileOut)
def get_profile(student_id: int, db: Session = Depends(get_db)):
    student = db.get(StudentProfile, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return _serialize_profile(student)


@router.put("/profiles/{student_id}", response_model=StudentProfileOut)
def update_profile(student_id: int, payload: StudentProfileCreate, db: Session = Depends(get_db)):
    student = db.get(StudentProfile, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")

    valid_skill_ids = {row[0] for row in db.query(Skill.id).all()}
    for sk in payload.skills:
        if sk.skill_id not in valid_skill_ids:
            raise HTTPException(status_code=400, detail=f"Unknown skill_id: {sk.skill_id}")

    student.full_name = payload.full_name
    student.email = payload.email
    student.degree = payload.degree
    student.branch = payload.branch
    student.semester = payload.semester
    student.cgpa = payload.cgpa
    student.interests_json = json.dumps(payload.interests)
    student.preferred_domains_json = json.dumps(payload.preferred_domains)
    student.target_role_id = payload.target_role_id
    student.certifications_json = json.dumps(payload.certifications)
    student.projects_summary = payload.projects_summary
    if payload.raw_resume_text:
        student.raw_resume_text = payload.raw_resume_text

    db.query(StudentSkill).filter(StudentSkill.student_id == student.id).delete()
    seen_skills: set[str] = set()
    for sk in payload.skills:
        if sk.skill_id in seen_skills:
            continue
        seen_skills.add(sk.skill_id)
        db.add(
            StudentSkill(
                student_id=student.id,
                skill_id=sk.skill_id,
                proficiency=sk.proficiency,
                source=sk.source,
                evidence=sk.evidence,
                confidence=sk.confidence,
                confirmed=sk.confirmed,
            )
        )

    db.commit()
    db.refresh(student)
    return _serialize_profile(student)
