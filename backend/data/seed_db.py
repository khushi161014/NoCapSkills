import json
from pathlib import Path
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import IndustryRole, LearningResource, ProjectTemplate, RoleRequirement, Skill


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def seed_database(db: Session | None = None, data_dir: Path | None = None) -> dict[str, int]:
    Base.metadata.create_all(bind=engine)
    close_session = False
    if db is None:
        db = SessionLocal()
        close_session = True

    data_path = data_dir or settings.data_dir

    try:
        taxonomy_data = load_json(data_path / "skills_taxonomy.json")
        roles_data = load_json(data_path / "industry_roles.json")
        resources_data = load_json(data_path / "learning_resources.json")
        projects_data = load_json(data_path / "project_templates.json")

        # Upsert skills
        skill_ids = set()
        for item in taxonomy_data["skills"]:
            skill_ids.add(item["id"])
            existing = db.get(Skill, item["id"])
            if existing:
                existing.name = item["name"]
                existing.category = item["category"]
                existing.aliases_json = json.dumps(item.get("aliases", []))
                existing.prerequisites_json = json.dumps(item.get("prerequisites", []))
                existing.description = item.get("description", "")
            else:
                db.add(
                    Skill(
                        id=item["id"],
                        name=item["name"],
                        category=item["category"],
                        aliases_json=json.dumps(item.get("aliases", [])),
                        prerequisites_json=json.dumps(item.get("prerequisites", [])),
                        description=item.get("description", ""),
                    )
                )
        db.flush()

        # Upsert roles & refresh requirements
        for role_item in roles_data["roles"]:
            role = db.get(IndustryRole, role_item["id"])
            if role:
                role.title = role_item["title"]
                role.domain = role_item["domain"]
                role.level = role_item["level"]
                role.summary = role_item["summary"]
                role.interest_tags_json = json.dumps(role_item.get("interest_tags", []))
                db.query(RoleRequirement).filter(RoleRequirement.role_id == role.id).delete()
            else:
                role = IndustryRole(
                    id=role_item["id"],
                    title=role_item["title"],
                    domain=role_item["domain"],
                    level=role_item["level"],
                    summary=role_item["summary"],
                    interest_tags_json=json.dumps(role_item.get("interest_tags", [])),
                )
                db.add(role)
            db.flush()

            for req in role_item["requirements"]:
                if req["skill_id"] not in skill_ids:
                    raise ValueError(f"Unknown skill_id '{req['skill_id']}' in role '{role_item['id']}'")
                db.add(
                    RoleRequirement(
                        role_id=role.id,
                        skill_id=req["skill_id"],
                        tier=req["tier"],
                        weight=float(req["weight"]),
                    )
                )

        # Refresh learning resources
        db.query(LearningResource).delete()
        for res in resources_data["resources"]:
            if res["skill_id"] not in skill_ids:
                raise ValueError(f"Unknown skill_id '{res['skill_id']}' in learning_resources.json")
            db.add(
                LearningResource(
                    skill_id=res["skill_id"],
                    title=res["title"],
                    resource_type=res["type"],
                    estimated_hours=int(res["estimated_hours"]),
                    url=res["url"],
                )
            )

        # Upsert project templates
        for proj in projects_data["projects"]:
            for sid in proj.get("skills_covered", []):
                if sid not in skill_ids:
                    raise ValueError(f"Unknown skill_id '{sid}' in project '{proj['id']}'")
            existing_proj = db.get(ProjectTemplate, proj["id"])
            if existing_proj:
                existing_proj.title = proj["title"]
                existing_proj.difficulty = proj["difficulty"]
                existing_proj.estimated_hours = int(proj["estimated_hours"])
                existing_proj.summary = proj["summary"]
                existing_proj.skills_covered_json = json.dumps(proj.get("skills_covered", []))
                existing_proj.deliverables_json = json.dumps(proj.get("deliverables", []))
            else:
                db.add(
                    ProjectTemplate(
                        id=proj["id"],
                        title=proj["title"],
                        difficulty=proj["difficulty"],
                        estimated_hours=int(proj["estimated_hours"]),
                        summary=proj["summary"],
                        skills_covered_json=json.dumps(proj.get("skills_covered", [])),
                        deliverables_json=json.dumps(proj.get("deliverables", [])),
                    )
                )

        db.commit()
        return {
            "skills": len(taxonomy_data["skills"]),
            "roles": len(roles_data["roles"]),
            "resources": len(resources_data["resources"]),
            "projects": len(projects_data["projects"]),
        }
    finally:
        if close_session:
            db.close()


if __name__ == "__main__":
    counts = seed_database()
    print(f"Seeded NoCapSkills database: {counts}")
