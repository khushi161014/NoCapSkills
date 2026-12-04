from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Skill(Base):
    __tablename__ = "skills_taxonomy"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)
    aliases_json = Column(Text, nullable=False, default="[]")
    prerequisites_json = Column(Text, nullable=False, default="[]")
    description = Column(Text, nullable=False, default="")


class IndustryRole(Base):
    __tablename__ = "industry_roles"

    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    domain = Column(String, nullable=False)
    level = Column(String, nullable=False)
    summary = Column(Text, nullable=False)
    interest_tags_json = Column(Text, nullable=False, default="[]")

    requirements = relationship("RoleRequirement", back_populates="role", cascade="all, delete-orphan")


class RoleRequirement(Base):
    __tablename__ = "role_skill_requirements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    role_id = Column(String, ForeignKey("industry_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = Column(String, ForeignKey("skills_taxonomy.id", ondelete="CASCADE"), nullable=False, index=True)
    tier = Column(String, nullable=False)  # core, important, preferred
    weight = Column(Float, nullable=False)

    role = relationship("IndustryRole", back_populates="requirements")
    skill = relationship("Skill")


class LearningResource(Base):
    __tablename__ = "learning_resources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    skill_id = Column(String, ForeignKey("skills_taxonomy.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    estimated_hours = Column(Integer, nullable=False, default=6)
    url = Column(String, nullable=False)


class ProjectTemplate(Base):
    __tablename__ = "project_templates"

    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    difficulty = Column(String, nullable=False)
    estimated_hours = Column(Integer, nullable=False, default=12)
    summary = Column(Text, nullable=False)
    skills_covered_json = Column(Text, nullable=False, default="[]")
    deliverables_json = Column(Text, nullable=False, default="[]")


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    degree = Column(String, nullable=False, default="B.Tech")
    branch = Column(String, nullable=False, default="CSE - Data Science")
    semester = Column(Integer, nullable=False, default=5)
    cgpa = Column(Float, nullable=True)
    interests_json = Column(Text, nullable=False, default="[]")
    preferred_domains_json = Column(Text, nullable=False, default="[]")
    target_role_id = Column(String, nullable=True)
    certifications_json = Column(Text, nullable=False, default="[]")
    projects_summary = Column(Text, nullable=False, default="")
    raw_resume_text = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    skills = relationship("StudentSkill", back_populates="student", cascade="all, delete-orphan")
    roadmap_items = relationship("RoadmapProgress", back_populates="student", cascade="all, delete-orphan")


class StudentSkill(Base):
    __tablename__ = "student_skills"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = Column(String, ForeignKey("skills_taxonomy.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency = Column(String, nullable=False, default="intermediate")
    source = Column(String, nullable=False, default="manual")
    evidence = Column(Text, nullable=False, default="Added by student")
    confidence = Column(Float, nullable=False, default=1.0)
    confirmed = Column(Boolean, nullable=False, default=True)

    student = relationship("StudentProfile", back_populates="skills")
    skill = relationship("Skill")


class RoadmapProgress(Base):
    __tablename__ = "roadmap_progress"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    role_id = Column(String, ForeignKey("industry_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    item_type = Column(String, nullable=False)  # skill or project
    item_id = Column(String, nullable=False)
    phase = Column(String, nullable=False)
    priority_score = Column(Float, nullable=False, default=0.0)
    status = Column(String, nullable=False, default="not_started")  # not_started, in_progress, completed
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    student = relationship("StudentProfile", back_populates="roadmap_items")
