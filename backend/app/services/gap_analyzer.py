import json
from collections import defaultdict
from sqlalchemy.orm import Session

from app.models import IndustryRole, StudentProfile
from app.services.matcher import SemanticSkillMatcher
from app.services.normalizer import SkillNormalizer


def compute_preference_alignment(student: StudentProfile, role: IndustryRole) -> float:
    interests = [i.strip().lower() for i in json.loads(student.interests_json or "[]") if i.strip()]
    preferred_domains = [d.strip().lower() for d in json.loads(student.preferred_domains_json or "[]") if d.strip()]
    role_tags = [t.strip().lower() for t in json.loads(role.interest_tags_json or "[]") if t.strip()]

    if not interests and not preferred_domains and not student.target_role_id:
        return 50.0  # Neutral baseline when preferences are not yet specified

    score = 0.0
    if student.target_role_id and student.target_role_id == role.id:
        score += 35.0

    role_domain_lower = role.domain.lower()
    if any(dom in role_domain_lower or role_domain_lower in dom for dom in preferred_domains):
        score += 25.0

    if interests and role_tags:
        hits = 0
        for interest in interests:
            if any(interest in tag or tag in interest for tag in role_tags) or interest in role_domain_lower:
                hits += 1
        overlap_ratio = min(1.0, hits / max(1, min(len(interests), 3)))
        score += 40.0 * overlap_ratio
    elif preferred_domains:
        score += 15.0

    return round(min(100.0, score), 1)


def analyze_student_against_role(
    student: StudentProfile,
    role: IndustryRole,
    normalizer: SkillNormalizer,
    matcher: SemanticSkillMatcher,
) -> dict:
    confirmed_skills = {s.skill_id: s for s in student.skills if s.confirmed}
    student_skill_ids = set(confirmed_skills.keys())

    total_weight = 0.0
    achieved_weight = 0.0
    matched_count = 0
    semantic_count = 0
    missing_count = 0

    cat_totals: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])  # [required_w, achieved_w]
    skills_breakdown: list[dict] = []

    for req in role.requirements:
        skill_meta = normalizer.skills[req.skill_id]
        status, match_score, matched_via_id, sim = matcher.find_best_skill_match(req.skill_id, student_skill_ids)

        total_weight += req.weight
        achieved_weight += req.weight * match_score
        cat_totals[skill_meta.category][0] += req.weight
        cat_totals[skill_meta.category][1] += req.weight * match_score

        matched_via_name = normalizer.skills[matched_via_id].name if matched_via_id else None
        evidence = None

        if status == "matched":
            matched_count += 1
            student_row = confirmed_skills[req.skill_id]
            evidence = student_row.evidence
            explanation = f"Direct match ({student_row.proficiency}; source: {student_row.source})."
        elif status == "semantic_match":
            semantic_count += 1
            evidence = confirmed_skills[matched_via_id].evidence if matched_via_id else None
            explanation = (
                f"Related skill credit via '{matched_via_name}' "
                f"(semantic similarity: {sim:.2f}, weighted credit: {match_score:.2f})."
            )
        else:
            missing_count += 1
            explanation = f"Not found in current profile; {req.tier} requirement for {role.title}."

        skills_breakdown.append(
            {
                "skill_id": req.skill_id,
                "skill_name": skill_meta.name,
                "category": skill_meta.category,
                "tier": req.tier,
                "weight": req.weight,
                "status": status,
                "match_score": match_score,
                "matched_via": matched_via_name,
                "similarity": sim,
                "explanation": explanation,
                "evidence": evidence,
            }
        )

    tier_order = {"core": 0, "important": 1, "preferred": 2}
    status_order = {"missing": 0, "semantic_match": 1, "matched": 2}
    skills_breakdown.sort(key=lambda x: (tier_order[x["tier"]], status_order[x["status"]], x["skill_name"]))

    skill_readiness_pct = round(100.0 * (achieved_weight / total_weight), 1) if total_weight > 0 else 0.0
    preference_alignment_pct = compute_preference_alignment(student, role)
    role_fit_pct = round(0.80 * skill_readiness_pct + 0.20 * preference_alignment_pct, 1)

    category_breakdown = []
    for cat, (req_w, ach_w) in sorted(cat_totals.items()):
        pct = round(100.0 * (ach_w / req_w), 1) if req_w > 0 else 0.0
        category_breakdown.append(
            {
                "category": cat,
                "required_weight": round(req_w, 2),
                "achieved_weight": round(ach_w, 2),
                "coverage_pct": pct,
            }
        )

    missing_core = [s["skill_name"] for s in skills_breakdown if s["status"] == "missing" and s["tier"] == "core"]
    matched_core = [s["skill_name"] for s in skills_breakdown if s["status"] == "matched" and s["tier"] == "core"]

    summary_parts = [
        f"Covers {matched_count} direct and {semantic_count} related skills out of {len(role.requirements)} role requirements."
    ]
    if matched_core:
        summary_parts.append(f"Strongest core matches: {', '.join(matched_core[:4])}.")
    if missing_core:
        summary_parts.append(f"Primary core gaps: {', '.join(missing_core[:4])}.")
    else:
        summary_parts.append("All core must-have skills are covered.")

    return {
        "role_id": role.id,
        "role_title": role.title,
        "domain": role.domain,
        "level": role.level,
        "summary": role.summary,
        "skill_readiness_pct": skill_readiness_pct,
        "preference_alignment_pct": preference_alignment_pct,
        "role_fit_pct": role_fit_pct,
        "matched_count": matched_count,
        "semantic_count": semantic_count,
        "missing_count": missing_count,
        "total_required_count": len(role.requirements),
        "explanation_summary": " ".join(summary_parts),
        "category_breakdown": category_breakdown,
        "skills_breakdown": skills_breakdown,
    }


def analyze_all_roles(
    db: Session,
    student: StudentProfile,
    normalizer: SkillNormalizer,
    matcher: SemanticSkillMatcher,
    selected_role_id: str | None = None,
) -> dict:
    roles = db.query(IndustryRole).all()
    analyses = [analyze_student_against_role(student, role, normalizer, matcher) for role in roles]
    analyses.sort(key=lambda r: (-r["role_fit_pct"], -r["skill_readiness_pct"], r["role_title"]))

    target_id = selected_role_id or student.target_role_id or (analyses[0]["role_id"] if analyses else None)
    selected = next((a for a in analyses if a["role_id"] == target_id), analyses[0])

    confirmed_count = sum(1 for s in student.skills if s.confirmed)
    return {
        "student_id": student.id,
        "student_name": student.full_name,
        "confirmed_skill_count": confirmed_count,
        "recommended_roles": analyses,
        "selected_role_analysis": selected,
    }
