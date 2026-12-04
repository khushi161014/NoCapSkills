import json
import re
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.models import Skill


@dataclass
class CanonicalSkill:
    id: str
    name: str
    category: str
    aliases: list[str]
    prerequisites: list[str]
    description: str


# Short/symbol-heavy terms need careful boundaries so "C" doesn't match "CSS" or "React",
# and "R" doesn't match every word containing "r".
STRICT_EXACT_CASE_TOKENS = {"r_lang": ["R"], "c_lang": ["C"]}


def _build_term_pattern(term: str, case_sensitive: bool = False) -> re.Pattern:
    escaped = re.escape(term.strip())
    # Use custom alphanumeric boundaries instead of \b so C++, C#, CI/CD, Node.js match cleanly.
    pattern_str = rf"(?<![A-Za-z0-9_+#.]){escaped}(?![A-Za-z0-9_+#])"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(pattern_str, flags)


class SkillNormalizer:
    def __init__(self, skills: list[CanonicalSkill]):
        self.skills = {s.id: s for s in skills}
        self.alias_lookup: dict[str, str] = {}
        self.patterns: list[tuple[str, str, re.Pattern, str]] = []  # (skill_id, term, regex, match_type)

        for skill in skills:
            self.alias_lookup[skill.id.lower()] = skill.id
            self.alias_lookup[skill.name.lower()] = skill.id

            if skill.id in STRICT_EXACT_CASE_TOKENS:
                for token in STRICT_EXACT_CASE_TOKENS[skill.id]:
                    self.patterns.append((skill.id, token, _build_term_pattern(token, case_sensitive=True), "exact"))
            else:
                self.patterns.append((skill.id, skill.name, _build_term_pattern(skill.name), "exact"))

            for alias in skill.aliases:
                alias_clean = alias.strip()
                if not alias_clean:
                    continue
                self.alias_lookup[alias_clean.lower()] = skill.id
                if len(alias_clean) <= 2 and alias_clean.isalpha():
                    # Avoid false positives on 1-2 char aliases like "np", "pd", "tf", "dl", "ml", "cv", "ts", "js", "py"
                    # unless bounded and not colliding; keep case-insensitive bounded for known tech tokens >= 2 chars
                    if alias_clean.lower() in {"js", "ts", "ml", "dl", "cv", "ai", "r", "c"}:
                        self.patterns.append(
                            (skill.id, alias_clean, _build_term_pattern(alias_clean, case_sensitive=False), "alias")
                        )
                    continue
                self.patterns.append((skill.id, alias_clean, _build_term_pattern(alias_clean), "alias"))

    @classmethod
    def from_db(cls, db: Session) -> "SkillNormalizer":
        rows = db.query(Skill).all()
        skills = [
            CanonicalSkill(
                id=row.id,
                name=row.name,
                category=row.category,
                aliases=json.loads(row.aliases_json),
                prerequisites=json.loads(row.prerequisites_json),
                description=row.description,
            )
            for row in rows
        ]
        return cls(skills)

    def normalize_term(self, raw_term: str) -> str | None:
        cleaned = raw_term.strip().lower()
        return self.alias_lookup.get(cleaned)

    def find_matches_in_text(self, text: str) -> list[tuple[str, str, str]]:
        """Returns list of (skill_id, matched_term, match_type)."""
        if not text:
            return []
        found: dict[str, tuple[str, str]] = {}
        for skill_id, term, pattern, match_type in self.patterns:
            if pattern.search(text):
                # Prefer exact over alias
                if skill_id not in found or (found[skill_id][1] == "alias" and match_type == "exact"):
                    found[skill_id] = (term, match_type)
        return [(sid, term, mtype) for sid, (term, mtype) in found.items()]
