from typing import Literal
from pydantic import BaseModel, Field


class SkillOut(BaseModel):
    id: str
    name: str
    category: str
    aliases: list[str]
    prerequisites: list[str]
    description: str


class StudentSkillInput(BaseModel):
    skill_id: str
    proficiency: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    source: str = "manual"
    evidence: str = "Added by student"
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    confirmed: bool = True


class StudentSkillOut(StudentSkillInput):
    skill_name: str
    category: str


class StudentProfileCreate(BaseModel):
    full_name: str = Field(..., min_length=1)
    email: str | None = None
    degree: str = "B.Tech"
    branch: str = "CSE - Data Science"
    semester: int = Field(default=5, ge=1, le=10)
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0)
    interests: list[str] = Field(default_factory=list)
    preferred_domains: list[str] = Field(default_factory=list)
    target_role_id: str | None = None
    certifications: list[str] = Field(default_factory=list)
    projects_summary: str = ""
    raw_resume_text: str = ""
    skills: list[StudentSkillInput] = Field(default_factory=list)


class StudentProfileOut(BaseModel):
    id: int
    full_name: str
    email: str | None
    degree: str
    branch: str
    semester: int
    cgpa: float | None
    interests: list[str]
    preferred_domains: list[str]
    target_role_id: str | None
    certifications: list[str]
    projects_summary: str
    skills: list[StudentSkillOut]


class ExtractedSkillCandidate(BaseModel):
    skill_id: str
    skill_name: str
    category: str
    match_type: Literal["exact", "alias", "semantic"]
    confidence: float
    source_section: str
    evidence: str


class ResumeParseResponse(BaseModel):
    filename: str
    char_count: int
    is_likely_scanned: bool
    warnings: list[str]
    sections_detected: dict[str, str]
    extracted_skills: list[ExtractedSkillCandidate]
    raw_text_preview: str


class RoleRequirementOut(BaseModel):
    skill_id: str
    skill_name: str
    category: str
    tier: Literal["core", "important", "preferred"]
    weight: float
    prerequisites: list[str]


class IndustryRoleOut(BaseModel):
    id: str
    title: str
    domain: str
    level: str
    summary: str
    interest_tags: list[str]
    requirements: list[RoleRequirementOut]


class SkillGapItem(BaseModel):
    skill_id: str
    skill_name: str
    category: str
    tier: Literal["core", "important", "preferred"]
    weight: float
    status: Literal["matched", "semantic_match", "missing"]
    match_score: float
    matched_via: str | None = None
    similarity: float | None = None
    explanation: str
    evidence: str | None = None


class CategoryBreakdown(BaseModel):
    category: str
    required_weight: float
    achieved_weight: float
    coverage_pct: float


class RoleAnalysisOut(BaseModel):
    role_id: str
    role_title: str
    domain: str
    level: str
    summary: str
    skill_readiness_pct: float
    preference_alignment_pct: float
    role_fit_pct: float
    matched_count: int
    semantic_count: int
    missing_count: int
    total_required_count: int
    explanation_summary: str
    category_breakdown: list[CategoryBreakdown]
    skills_breakdown: list[SkillGapItem]


class AnalysisResponse(BaseModel):
    student_id: int
    student_name: str
    confirmed_skill_count: int
    recommended_roles: list[RoleAnalysisOut]
    selected_role_analysis: RoleAnalysisOut


class LearningResourceOut(BaseModel):
    title: str
    resource_type: str
    estimated_hours: int
    url: str


class RoadmapSkillItemOut(BaseModel):
    item_id: str
    skill_name: str
    category: str
    tier: str
    phase: str
    priority_score: float
    prerequisites: list[str]
    prerequisites_met: bool
    reason: str
    status: Literal["not_started", "in_progress", "completed"]
    resources: list[LearningResourceOut]


class RoadmapProjectItemOut(BaseModel):
    item_id: str
    title: str
    difficulty: str
    estimated_hours: int
    summary: str
    skills_covered: list[str]
    missing_skills_addressed: list[str]
    deliverables: list[str]
    status: Literal["not_started", "in_progress", "completed"]


class RoadmapResponse(BaseModel):
    student_id: int
    role_id: str
    role_title: str
    current_readiness_pct: float
    projected_readiness_pct: float
    total_estimated_hours: int
    phases: dict[str, list[RoadmapSkillItemOut]]
    recommended_projects: list[RoadmapProjectItemOut]


class ProgressUpdateRequest(BaseModel):
    student_id: int
    role_id: str
    item_type: Literal["skill", "project"]
    item_id: str
    status: Literal["not_started", "in_progress", "completed"]
