import json
from collections import defaultdict
from sqlalchemy.orm import Session

from app.models import IndustryRole, LearningResource, ProjectTemplate, RoadmapProgress, StudentProfile
from app.services.gap_analyzer import analyze_student_against_role
from app.services.matcher import SemanticSkillMatcher
from app.services.normalizer import SkillNormalizer

PHASE_1 = "Phase 1: Immediate Focus"
PHASE_2 = "Phase 2: Core Competency Build"
PHASE_3 = "Phase 3: Specialization & Polish"


def generate_roadmap(
    db: Session,
    student: StudentProfile,
    role: IndustryRole,
    normalizer: SkillNormalizer,
    matcher: SemanticSkillMatcher,
) -> dict:
    analysis = analyze_student_against_role(student, role, normalizer, matcher)
    student_skill_ids = {s.skill_id for s in student.skills if s.confirmed}

    # Load saved progress for this student & role
    progress_rows = (
        db.query(RoadmapProgress)
        .filter(RoadmapProgress.student_id == student.id, RoadmapProgress.role_id == role.id)
        .all()
    )
    saved_status = {(row.item_type, row.item_id): row.status for row in progress_rows}

    # Load learning resources grouped by skill_id
    resources_by_skill: dict[str, list[dict]] = defaultdict(list)
    for res in db.query(LearningResource).all():
        resources_by_skill[res.skill_id].append(
            {
                "title": res.title,
                "resource_type": res.resource_type,
                "estimated_hours": res.estimated_hours,
                "url": res.url,
            }
        )

    phases: dict[str, list[dict]] = {PHASE_1: [], PHASE_2: [], PHASE_3: []}
    gap_skill_ids: set[str] = set()
    total_hours = 0

    for item in analysis["skills_breakdown"]:
        skill_id = item["skill_id"]
        status = saved_status.get(("skill", skill_id), "not_started")
        # Include missing skills, semantic matches that need strengthening, or items already tracked in roadmap
        if item["status"] == "matched" and status == "not_started":
            continue

        if item["status"] != "matched":
            gap_skill_ids.add(skill_id)

        skill_meta = normalizer.skills[skill_id]
        prereqs = skill_meta.prerequisites
        prereqs_met = all(p in student_skill_ids for p in prereqs)
        prereq_names = [normalizer.skills[p].name for p in prereqs if p in normalizer.skills]

        prereq_factor = 1.25 if prereqs_met else 0.85
        priority_score = round(item["weight"] * (1.0 - item["match_score"]) * prereq_factor, 3)

        if item["status"] == "semantic_match" or item["tier"] == "preferred":
            phase = PHASE_3
        elif prereqs_met and item["tier"] in {"core", "important"}:
            phase = PHASE_1
        else:
            phase = PHASE_2

        if item["status"] == "matched" and status == "completed":
            # Keep completed items visible in the phase they belong to
            phase = PHASE_1 if prereqs_met and item["tier"] != "preferred" else PHASE_2

        reason = (
            f"Prerequisites satisfied ({', '.join(prereq_names) if prereq_names else 'None required'}); "
            f"{item['tier']} requirement for {role.title}."
            if prereqs_met
            else f"Complete prerequisite(s) first: {', '.join(prereq_names)}."
        )
        if item["status"] == "semantic_match":
            reason = f"Upgrade from partial semantic match ({item['matched_via']}, {item['similarity']:.2f}) to direct proficiency."

        res_list = resources_by_skill.get(skill_id, [])
        if status != "completed":
            total_hours += sum(r["estimated_hours"] for r in res_list[:1])

        phases[phase].append(
            {
                "item_id": skill_id,
                "skill_name": item["skill_name"],
                "category": item["category"],
                "tier": item["tier"],
                "phase": phase,
                "priority_score": priority_score,
                "prerequisites": prereq_names,
                "prerequisites_met": prereqs_met,
                "reason": reason,
                "status": status,
                "resources": res_list,
            }
        )

    for phase_name in phases:
        phases[phase_name].sort(key=lambda x: (-x["priority_score"], x["skill_name"]))

    # Recommend top 3 projects maximizing coverage of gap skills & role requirements
    role_skill_ids = {req.skill_id for req in role.requirements}
    all_projects = db.query(ProjectTemplate).all()
    scored_projects = []

    for proj in all_projects:
        covered = json.loads(proj.skills_covered_json or "[]")
        gap_overlap = [normalizer.skills[sid].name for sid in covered if sid in gap_skill_ids and sid in normalizer.skills]
        role_overlap = [sid for sid in covered if sid in role_skill_ids]
        if not role_overlap:
            continue

        score = len(gap_overlap) * 2.5 + len(role_overlap)
        scored_projects.append((score, proj, covered, gap_overlap))

    scored_projects.sort(key=lambda x: (-x[0], x[1].estimated_hours))

    recommended_projects = []
    for _, proj, covered, gap_overlap in scored_projects[:3]:
        proj_status = saved_status.get(("project", proj.id), "not_started")
        if proj_status != "completed":
            total_hours += proj.estimated_hours
        recommended_projects.append(
            {
                "item_id": proj.id,
                "title": proj.title,
                "difficulty": proj.difficulty,
                "estimated_hours": proj.estimated_hours,
                "summary": proj.summary,
                "skills_covered": [normalizer.skills[s].name for s in covered if s in normalizer.skills],
                "missing_skills_addressed": gap_overlap,
                "deliverables": json.loads(proj.deliverables_json or "[]"),
                "status": proj_status,
            }
        )

    # Projected readiness if all Phase 1 & 2 skills are completed
    total_req_w = sum(req.weight for req in role.requirements)
    phase1_2_gain = sum(
        req.weight * (1.0 - next(i["match_score"] for i in analysis["skills_breakdown"] if i["skill_id"] == req.skill_id))
        for req in role.requirements
        if req.skill_id in {item["item_id"] for item in phases[PHASE_1] + phases[PHASE_2] if item["status"] != "completed"}
    )
    projected_readiness_pct = (
        min(100.0, round(analysis["skill_readiness_pct"] + (100.0 * phase1_2_gain / total_req_w), 1))
        if total_req_w > 0
        else analysis["skill_readiness_pct"]
    )

    return {
        "student_id": student.id,
        "role_id": role.id,
        "role_title": role.title,
        "current_readiness_pct": analysis["skill_readiness_pct"],
        "projected_readiness_pct": projected_readiness_pct,
        "total_estimated_hours": total_hours,
        "phases": phases,
        "recommended_projects": recommended_projects,
    }
