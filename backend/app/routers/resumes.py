from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ResumeParseResponse
from app.services.normalizer import SkillNormalizer
from app.services.pdf_parser import parse_resume_pdf, segment_resume_sections
from app.services.skill_extractor import extract_skills_from_sections

router = APIRouter(prefix="/api/resumes", tags=["Resume Parsing"])


@router.post("/parse", response_model=ResumeParseResponse)
async def parse_resume(
    request: Request,
    file: UploadFile | None = File(default=None),
    raw_text: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    if file is None and (not raw_text or not raw_text.strip()):
        raise HTTPException(status_code=400, detail="Provide either a PDF resume file or raw resume text.")

    normalizer = getattr(request.app.state, "normalizer", None) or SkillNormalizer.from_db(db)
    matcher = getattr(request.app.state, "matcher", None)

    if file is not None:
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported for resume upload.")
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="Uploaded PDF file is empty.")
        parsed = parse_resume_pdf(file_bytes)
        filename = file.filename
        text_to_scan = parsed.raw_text
        sections = parsed.sections
        char_count = parsed.char_count
        is_likely_scanned = parsed.is_likely_scanned
        warnings = parsed.warnings
    else:
        filename = "pasted_resume.txt"
        text_to_scan = raw_text.strip()
        sections = segment_resume_sections(text_to_scan)
        char_count = len(text_to_scan)
        is_likely_scanned = False
        warnings = []

    extracted = extract_skills_from_sections(
        sections=sections,
        normalizer=normalizer,
        matcher=matcher,
        raw_text=text_to_scan,
    )

    return ResumeParseResponse(
        filename=filename,
        char_count=char_count,
        is_likely_scanned=is_likely_scanned,
        warnings=warnings,
        sections_detected=sections,
        extracted_skills=extracted,
        raw_text_preview=text_to_scan[:1200],
    )
