import re
from app.services.matcher import SemanticSkillMatcher
from app.services.normalizer import SkillNormalizer


def extract_skills_from_sections(
    sections: dict[str, str],
    normalizer: SkillNormalizer,
    matcher: SemanticSkillMatcher | None = None,
    raw_text: str = "",
) -> list[dict]:
    """
    Extracts canonical technical and soft skills section-by-section with explicit evidence.
    """
    candidates: dict[str, dict] = {}

    section_priority = ["skills", "projects", "experience", "certifications", "summary", "education", "general"]
    ordered_sections = [(sec, sections[sec]) for sec in section_priority if sec in sections]
    for sec, content in sections.items():
        if sec not in section_priority:
            ordered_sections.append((sec, content))

    if not ordered_sections and raw_text.strip():
        ordered_sections = [("general", raw_text)]

    for sec_name, content in ordered_sections:
        matches = normalizer.find_matches_in_text(content)
        for skill_id, matched_term, match_type in matches:
            skill = normalizer.skills[skill_id]
            base_conf = 0.98 if match_type == "exact" else 0.90
            if sec_name in {"projects", "experience"}:
                base_conf = min(0.99, base_conf + 0.01)

            evidence = f"Matched '{matched_term}' in {sec_name.title()} section"
            if skill_id not in candidates or base_conf > candidates[skill_id]["confidence"]:
                candidates[skill_id] = {
                    "skill_id": skill_id,
                    "skill_name": skill.name,
                    "category": skill.category,
                    "match_type": match_type,
                    "confidence": round(base_conf, 2),
                    "source_section": sec_name,
                    "evidence": evidence,
                }

    # Secondary pass: semantic phrase discovery on project/experience bullets for unnormalized phrasing
    if matcher is not None:
        semantic_sections = ["projects", "experience", "summary"]
        for sec_name in semantic_sections:
            text = sections.get(sec_name, "")
            if not text:
                continue
            chunks = [c.strip() for c in re.split(r"[.\n;•]+", text) if 18 <= len(c.strip()) <= 180]
            for chunk in chunks[:25]:
                for skill_id, sim in matcher.match_phrase_to_skills(chunk, top_k=1, min_similarity=0.72):
                    if skill_id in candidates:
                        continue
                    skill = normalizer.skills[skill_id]
                    candidates[skill_id] = {
                        "skill_id": skill_id,
                        "skill_name": skill.name,
                        "category": skill.category,
                        "match_type": "semantic",
                        "confidence": round(sim, 2),
                        "source_section": sec_name,
                        "evidence": f"Semantic match from {sec_name.title()}: \"{chunk[:75]}...\""
                        if len(chunk) > 75
                        else f"Semantic match from {sec_name.title()}: \"{chunk}\"",
                    }

    return sorted(candidates.values(), key=lambda x: (-x["confidence"], x["category"], x["skill_name"]))
