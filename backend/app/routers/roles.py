import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import IndustryRole
from app.schemas import IndustryRoleOut, RoleRequirementOut

router = APIRouter(prefix="/api/roles", tags=["Industry Roles"])


def _serialize_role(role: IndustryRole) -> IndustryRoleOut:
    reqs = [
        RoleRequirementOut(
            skill_id=r.skill_id,
            skill_name=r.skill.name,
            category=r.skill.category,
            tier=r.tier,
            weight=r.weight,
            prerequisites=json.loads(r.skill.prerequisites_json or "[]"),
        )
        for r in role.requirements
        if r.skill is not None
    ]
    tier_order = {"core": 0, "important": 1, "preferred": 2}
    reqs.sort(key=lambda x: (tier_order.get(x.tier, 9), x.skill_name))

    return IndustryRoleOut(
        id=role.id,
        title=role.title,
        domain=role.domain,
        level=role.level,
        summary=role.summary,
        interest_tags=json.loads(role.interest_tags_json or "[]"),
        requirements=reqs,
    )


@router.get("", response_model=list[IndustryRoleOut])
def list_roles(db: Session = Depends(get_db)):
    roles = db.query(IndustryRole).order_by(IndustryRole.title).all()
    return [_serialize_role(r) for r in roles]


@router.get("/{role_id}", response_model=IndustryRoleOut)
def get_role(role_id: str, db: Session = Depends(get_db)):
    role = db.get(IndustryRole, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return _serialize_role(role)
