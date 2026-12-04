import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import app
from app.services.matcher import SemanticSkillMatcher
from app.services.normalizer import SkillNormalizer
from app.services.pdf_parser import segment_resume_sections
from app.services.skill_extractor import extract_skills_from_sections
from data.seed_db import seed_database


@pytest.fixture(scope="module")
def client():
    # Disable heavy HuggingFace network download in automated unit tests for speed/determinism
    settings.enable_semantic_model = False
    seed_database()
    with TestClient(app) as c:
        yield c


def test_seed_and_roles_endpoint(client: TestClient):
    resp = client.get("/api/roles")
    assert resp.status_code == 200
    roles = resp.json()
    assert len(roles) == 10
    titles = {r["title"] for r in roles}
    assert "Data Scientist" in titles
    assert "Python Backend Developer" in titles


def test_normalizer_disambiguation_and_aliases(client: TestClient):
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        normalizer = SkillNormalizer.from_db(db)
        matcher = SemanticSkillMatcher(list(normalizer.skills.values()))

        # Java vs JavaScript disambiguation guard
        assert matcher.similarity_between_skills("java", "javascript") == 0.0
        assert matcher.similarity_between_skills("c_lang", "cpp") == 0.0

        # Boundary-safe extraction: CSS should NOT match C; React should NOT match R
        matches = normalizer.find_matches_in_text("Skills: HTML, CSS, React, Scikit-Learn, Postgres, Docker")
        matched_ids = {m[0] for m in matches}
        assert "html_css" in matched_ids
        assert "react" in matched_ids
        assert "scikit_learn" in matched_ids
        assert "sql" in matched_ids
        assert "docker" in matched_ids
        assert "c_lang" not in matched_ids
        assert "r_lang" not in matched_ids
    finally:
        db.close()


def test_resume_text_parsing_and_section_evidence(client: TestClient):
    sample_resume = """
    SUMMARY
    B.Tech CSE Data Science student passionate about analytics and machine learning.

    TECHNICAL SKILLS
    Python, SQL, Pandas, NumPy, Scikit-learn, Git, Communication

    PROJECTS
    Student Churn Prediction: Performed EDA and built classification models using Matplotlib and Pandas.
    """
    resp = client.post("/api/resumes/parse", data={"raw_text": sample_resume})
    assert resp.status_code == 200
    data = resp.json()
    extracted_ids = {s["skill_id"]: s for s in data["extracted_skills"]}
    assert "python" in extracted_ids
    assert "sql" in extracted_ids
    assert "pandas" in extracted_ids
    assert "scikit_learn" in extracted_ids
    assert "eda" in extracted_ids
    assert "data_visualization" in extracted_ids
    assert "communication" in extracted_ids


def test_end_to_end_profile_analysis_and_roadmap_progress(client: TestClient):
    # 1. Create student profile
    payload = {
        "full_name": "Khushi Thakur",
        "email": "khushi@example.edu",
        "degree": "B.Tech",
        "branch": "CSE - Data Science",
        "semester": 5,
        "cgpa": 8.4,
        "interests": ["data", "machine learning", "analytics"],
        "preferred_domains": ["Data Science & ML"],
        "target_role_id": "data_scientist",
        "certifications": ["Kaggle Intro to Machine Learning"],
        "projects_summary": "Built retail EDA notebook using Python and Pandas.",
        "skills": [
            {"skill_id": "python", "proficiency": "intermediate", "source": "resume_skills", "evidence": "Skills section"},
            {"skill_id": "pandas", "proficiency": "intermediate", "source": "resume_projects", "evidence": "Projects section"},
            {"skill_id": "sql", "proficiency": "beginner", "source": "manual", "evidence": "Added by student"},
        ],
    }
    create_resp = client.post("/api/profiles", json=payload)
    assert create_resp.status_code == 200
    student_id = create_resp.json()["id"]

    # 2. Run skill-gap analysis
    analysis_resp = client.get(f"/api/analyze/{student_id}?role_id=data_scientist")
    assert analysis_resp.status_code == 200
    analysis = analysis_resp.json()
    ds_analysis = analysis["selected_role_analysis"]
    assert ds_analysis["role_id"] == "data_scientist"
    initial_readiness = ds_analysis["skill_readiness_pct"]
    assert 0.0 < initial_readiness < 100.0
    assert ds_analysis["matched_count"] >= 3

    # 3. Generate roadmap
    roadmap_resp = client.get(f"/api/roadmap/{student_id}/data_scientist")
    assert roadmap_resp.status_code == 200
    roadmap = roadmap_resp.json()
    assert len(roadmap["recommended_projects"]) >= 1
    phase1_items = roadmap["phases"]["Phase 1: Immediate Focus"]
    assert len(phase1_items) >= 1

    # 4. Mark a missing core skill (e.g., statistics) as completed and verify readiness increases monotonically
    progress_resp = client.post(
        "/api/progress",
        json={
            "student_id": student_id,
            "role_id": "data_scientist",
            "item_type": "skill",
            "item_id": "statistics",
            "status": "completed",
        },
    )
    assert progress_resp.status_code == 200
    updated_roadmap = progress_resp.json()
    assert updated_roadmap["current_readiness_pct"] > initial_readiness

    # 5. Update profile via PUT and verify persisted changes
    payload["skills"].append(
        {"skill_id": "numpy", "proficiency": "intermediate", "source": "manual", "evidence": "Verified in review"}
    )
    put_resp = client.put(f"/api/profiles/{student_id}", json=payload)
    assert put_resp.status_code == 200
    assert any(s["skill_id"] == "numpy" for s in put_resp.json()["skills"])


def test_pdf_parser_handles_non_text_gracefully():
    from app.services.pdf_parser import parse_resume_pdf

    parsed = parse_resume_pdf(b"%PDF-1.4\n%empty")
    assert parsed.is_likely_scanned is True
    assert len(parsed.warnings) >= 1

