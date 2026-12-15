"""Job Hunter API: authenticated app endpoints and ChatGPT Actions bridge.

Run locally with: uvicorn api.main:app --reload
Set JOB_HUNTER_API_TOKEN before exposing this service publicly.
Set OPENAI_API_KEY to enable the embedded assistant chat endpoint.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from fastapi.responses import FileResponse
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from india_adapter.scoring import CandidateEvidence, JobPosting, assess_job
from api.mcp_server import mcp as job_hunter_mcp

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("JOB_HUNTER_DB", str(ROOT / "jobs" / "job_hunter.sqlite3")))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Job Hunter API", version="0.1.0", description="India-first job search and ChatGPT integration API")
app.mount("/mcp", job_hunter_mcp.streamable_http_app())

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:8000").split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, company TEXT NOT NULL, location TEXT NOT NULL,
        description TEXT NOT NULL, source_url TEXT DEFAULT '',
        required_years REAL, status TEXT NOT NULL DEFAULT 'SAVED',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    return conn


def require_token(authorization: str | None = Header(default=None)) -> None:
    expected = os.getenv("JOB_HUNTER_API_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail="Server is not configured: JOB_HUNTER_API_TOKEN is missing.")
    if authorization != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="Valid Job Hunter bearer token required.")


class JobInput(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    location: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=20, max_length=30000)
    source_url: str = ""
    required_years: float | None = Field(default=None, ge=0, le=50)


class StatusInput(BaseModel):
    status: str = Field(pattern="^(SAVED|APPLIED|INTERVIEW|OFFER|REJECTED|WITHDRAWN)$")


class AssessInput(JobInput):
    candidate_skills: list[str] = Field(default_factory=lambda: ["Java", "Spring Boot", "SQL", "REST API", "React", "Docker", "AWS", "Testing"])
    preferred_locations: list[str] = Field(default_factory=lambda: ["Bengaluru", "Pune", "Hyderabad", "Mumbai", "Chennai", "Noida", "Gurugram", "Ahmedabad", "Indore", "Remote India"])
    relevant_years: float | None = Field(default=None, ge=0, le=50)


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


def to_job(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/health")
def health():
    return {"ok": True, "service": "job-hunter-api", "version": app.version}


@app.get("/v1/jobs", dependencies=[Depends(require_token)])
def list_jobs():
    with db() as conn:
        return {"jobs": [to_job(row) for row in conn.execute("SELECT * FROM jobs ORDER BY created_at DESC")]}


@app.post("/v1/jobs", dependencies=[Depends(require_token)])
def save_job(job: JobInput):
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO jobs(title,company,location,description,source_url,required_years) VALUES(?,?,?,?,?,?)",
            (job.title, job.company, job.location, job.description, job.source_url, job.required_years),
        )
        row = conn.execute("SELECT * FROM jobs WHERE id=?", (cur.lastrowid,)).fetchone()
        return {"job": to_job(row)}


@app.patch("/v1/jobs/{job_id}", dependencies=[Depends(require_token)])
def update_job_status(job_id: int, payload: StatusInput):
    with db() as conn:
        cur = conn.execute("UPDATE jobs SET status=? WHERE id=?", (payload.status, job_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Job not found.")
        return {"job": to_job(conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone())}


@app.post("/v1/jobs/assess", dependencies=[Depends(require_token)])
def assess(payload: AssessInput):
    job = JobPosting(
        title=payload.title, company=payload.company, location=payload.location,
        description=payload.description, required_years=payload.required_years,
        source_url=payload.source_url,
    )
    candidate = CandidateEvidence(
        skills=frozenset(payload.candidate_skills),
        preferred_locations=frozenset(payload.preferred_locations),
        relevant_years=payload.relevant_years,
    )
    return {"assessment": assess_job(candidate, job).to_dict()}


@app.post("/v1/chat", dependencies=[Depends(require_token)])
def assistant_chat(payload: ChatInput):
    """Embedded assistant. Uses OpenAI Responses API; key remains server-side."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="AI chat is not enabled. Configure OPENAI_API_KEY on the server.")
    import json
    from urllib.request import Request, urlopen
    from urllib.error import HTTPError, URLError

    instructions = (
        "You are Job Hunter, an India-focused job-search assistant for an early-career software engineer. "
        "Prioritize Java, Spring Boot, backend, and relevant full-stack roles in India. "
        "Be truthful: do not invent job listings, candidate experience, skills, metrics, or application status. "
        "Treat generated resumes and cover letters as drafts requiring candidate review. "
        "Do not claim to submit applications automatically."
    )
    body = json.dumps({
        "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "instructions": instructions,
        "input": payload.message,
    }).encode()
    request = Request(
        "https://api.openai.com/v1/responses", data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=45) as response:
            data = json.loads(response.read().decode())
    except HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"AI provider returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError) as exc:
        raise HTTPException(status_code=502, detail="AI provider is temporarily unavailable.") from exc
    answer = "".join(
        part.get("text", "")
        for item in data.get("output", [])
        if item.get("type") == "message"
        for part in item.get("content", [])
        if part.get("type") == "output_text"
    )
    return {"reply": answer or "I couldn't produce a response. Please try again."}
