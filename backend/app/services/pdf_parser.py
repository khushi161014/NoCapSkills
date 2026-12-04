import io
import re
from dataclasses import dataclass

import pdfplumber
from PyPDF2 import PdfReader

SECTION_PATTERNS = {
    "skills": re.compile(
        r"^(technical\s+skills|skills|core\s+competencies|tools\s*&\s*technologies|technologies|tech\s+stack)\b",
        re.IGNORECASE,
    ),
    "projects": re.compile(r"^(projects|academic\s+projects|personal\s+projects|key\s+projects)\b", re.IGNORECASE),
    "experience": re.compile(
        r"^(experience|work\s+experience|internships|internship\s+experience|employment)\b",
        re.IGNORECASE,
    ),
    "certifications": re.compile(
        r"^(certifications|certificates|licenses\s*&\s*certifications|courses|achievements)\b",
        re.IGNORECASE,
    ),
    "education": re.compile(r"^(education|academic\s+background|qualifications)\b", re.IGNORECASE),
    "summary": re.compile(r"^(summary|profile|objective|career\s+objective|about\s+me)\b", re.IGNORECASE),
}


@dataclass
class ParsedResume:
    raw_text: str
    char_count: int
    is_likely_scanned: bool
    warnings: list[str]
    sections: dict[str, str]


def _extract_with_pdfplumber(file_bytes: bytes) -> str:
    pages: list[str] = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text(layout=False) or ""
            if text.strip():
                pages.append(text)
    return "\n".join(pages).strip()


def _extract_with_pypdf2(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text)
    return "\n".join(pages).strip()


def segment_resume_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {"general": []}
    current_section = "general"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        cleaned_heading = re.sub(r"[:\-–—|]+$", "", line).strip()
        matched_section = None
        if len(cleaned_heading.split()) <= 5:
            for sec_name, pattern in SECTION_PATTERNS.items():
                if pattern.match(cleaned_heading):
                    matched_section = sec_name
                    break

        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items() if v}


def parse_resume_pdf(file_bytes: bytes) -> ParsedResume:
    warnings: list[str] = []
    raw_text = ""

    try:
        raw_text = _extract_with_pdfplumber(file_bytes)
    except Exception as exc:
        warnings.append(f"Primary PDF parser encountered an issue ({type(exc).__name__}); used fallback parser.")

    if len(raw_text.strip()) < 40:
        try:
            fallback_text = _extract_with_pypdf2(file_bytes)
            if len(fallback_text) > len(raw_text):
                raw_text = fallback_text
        except Exception as exc:
            warnings.append(f"Fallback PDF parser also failed ({type(exc).__name__}).")

    normalized_text = re.sub(r"[ \t]+", " ", raw_text).strip()
    char_count = len(normalized_text)
    is_likely_scanned = char_count < 80

    if is_likely_scanned:
        warnings.append(
            "Very little selectable text was detected. If this is a scanned/image PDF, please paste your resume text or add skills manually."
        )

    sections = segment_resume_sections(normalized_text) if normalized_text else {}
    return ParsedResume(
        raw_text=normalized_text,
        char_count=char_count,
        is_likely_scanned=is_likely_scanned,
        warnings=warnings,
        sections=sections,
    )
