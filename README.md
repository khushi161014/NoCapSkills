# NoCapSkills: Skill Data That Doesn't Lie

AI-assisted, **explainable** student skill-gap analysis and career-guidance platform aligned with **SIH PS-134** (V Semester B.Tech. CSE – Data Science Minor Project).

## Core Principles
- **Transparent Matching:** Combines exact/alias canonical normalization with bounded semantic similarity (`sentence-transformers` `all-MiniLM-L6-v2` + negative-pair disambiguation guards + deterministic TF-IDF fallback).
- **No Black-Box Career Prediction:** Career roles are ranked by decomposed **Skill Readiness (80%)** and **Preference Alignment (20%)**, never opaque career predictions.
- **Actionable Roadmaps:** Converts skill gaps into prerequisite-ordered learning phases, curated resources, and high-coverage capstone projects with live progress tracking in SQLite.

## Project Structure
- `backend/` — FastAPI REST API, SQLite ORM models, PDF parser (`pdfplumber` + `PyPDF2`), NLP normalizer/extractor, semantic matcher, gap analyzer, roadmap engine, and `pytest` suite.
- `frontend/` — React + Vite + Tailwind CSS + Recharts interactive 4-step student dashboard.
- `notebooks/` — Jupyter notebooks for Data Curation EDA and Skill Extraction/Matching Evaluation.

## Quick Start

### 1. Backend Setup
```powershell
python -m venv .venv
.venv\Scripts\pip.exe install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python.exe -m data.seed_db
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
API docs will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173`.

### 3. Run Tests
```powershell
cd backend
..\.venv\Scripts\pytest.exe -v
```
