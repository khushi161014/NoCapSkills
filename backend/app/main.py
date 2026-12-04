from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal
from app.routers import analysis, profiles, resumes, roadmap, roles
from app.services.matcher import SemanticSkillMatcher
from app.services.normalizer import SkillNormalizer
from data.seed_db import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        seed_database(db=db)
        normalizer = SkillNormalizer.from_db(db)
        matcher = SemanticSkillMatcher(list(normalizer.skills.values()))
        app.state.normalizer = normalizer
        app.state.matcher = matcher
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Explainable Student Skill-Gap Analysis & Career Guidance Platform (NoCapSkills)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(profiles.router)
app.include_router(resumes.router)
app.include_router(roles.router)
app.include_router(analysis.router)
app.include_router(roadmap.router)


@app.get("/api/health")
def health_check():
    matcher = getattr(app.state, "matcher", None)
    return {
        "status": "ok",
        "app": settings.app_name,
        "matcher_backend": matcher.backend_mode if matcher else "uninitialized",
    }
