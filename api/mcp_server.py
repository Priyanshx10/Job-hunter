"""Job Hunter MCP tools for ChatGPT.

Exposes a small set of authenticated operations over Streamable HTTP.
The existing FastAPI app remains the source of truth for saved jobs.
"""
from __future__ import annotations

import os
from typing import Any

from mcp.server.fastmcp import FastMCP
from india_adapter.scoring import CandidateEvidence, JobPosting, assess_job
from api.main import db, to_job

mcp = FastMCP(
    "Job Hunter",
    instructions=(
        "You are connected to the user's India-focused Job Hunter workspace. "
        "Prioritize Java backend, Spring Boot, Software Engineer I, Associate Software "
        "Engineer, and relevant full-stack roles in India. Never invent job data. "
        "Treat generated application documents as drafts. Never claim an application "
        "was submitted unless the user confirms it."
    ),
    port=int(os.getenv("PORT", "10000")),
    stateless_http=True,
    json_response=True,
)


def _authorized(token: str) -> None:
    expected = os.getenv("JOB_HUNTER_API_TOKEN")
    if not expected:
        raise ValueError("Server is not configured: JOB_HUNTER_API_TOKEN is missing.")
    if token != expected:
        raise ValueError("Invalid Job Hunter API token.")


@mcp.tool()
def list_saved_jobs(token: str, limit: int = 50) -> dict[str, Any]:
    """List saved job opportunities and application statuses. Limit must be 1-100."""
    _authorized(token)
    limit = max(1, min(int(limit), 100))
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return {"jobs": [to_job(row) for row in rows], "count": len(rows)}


@mcp.tool()
def save_job(
    token: str,
    title: str,
    company: str,
    location: str,
    description: str,
    source_url: str = "",
    required_years: float | None = None,
) -> dict[str, Any]:
    """Save a verified job posting after checking it is not a duplicate."""
    _authorized(token)
    title, company, location, description = (
        title.strip(), company.strip(), location.strip(), description.strip()
    )
    if len(title) < 2 or not company or not location or len(description) < 20:
        raise ValueError("Provide title, company, location and a description of at least 20 characters.")
    if required_years is not None and not 0 <= required_years <= 50:
        raise ValueError("required_years must be between 0 and 50.")
    with db() as conn:
        existing = conn.execute(
            "SELECT * FROM jobs WHERE lower(title)=lower(?) AND lower(company)=lower(?)",
            (title, company),
        ).fetchone()
        if existing:
            return {"job": to_job(existing), "duplicate": True}
        cur = conn.execute(
            """INSERT INTO jobs(title,company,location,description,source_url,required_years)
               VALUES(?,?,?,?,?,?)""",
            (title, company, location, description, source_url.strip(), required_years),
        )
        row = conn.execute("SELECT * FROM jobs WHERE id=?", (cur.lastrowid,)).fetchone()
        return {"job": to_job(row), "duplicate": False}


@mcp.tool()
def assess_job_fit(
    token: str,
    title: str,
    company: str,
    location: str,
    description: str,
    candidate_skills: list[str] | None = None,
    relevant_years: float | None = None,
    required_years: float | None = None,
) -> dict[str, Any]:
    """Assess a job against the India-focused candidate profile; returns score and evidence."""
    _authorized(token)
    if len(description) < 20:
        raise ValueError("Job description must contain at least 20 characters.")
    skills = candidate_skills or [
        "Java", "Spring Boot", "SQL", "PostgreSQL", "REST API", "React",
        "Node.js", "Docker", "AWS", "Microservices", "JUnit", "Git"
    ]
    candidate = CandidateEvidence(
        skills=frozenset(skills),
        preferred_locations=frozenset([
            "Bengaluru", "Pune", "Hyderabad", "Mumbai", "Chennai",
            "Noida", "Gurugram", "Ahmedabad", "Indore", "Remote India"
        ]),
        relevant_years=relevant_years,
    )
    job = JobPosting(
        title=title, company=company, location=location,
        description=description, source_url="", required_years=required_years,
    )
    return {"assessment": assess_job(candidate, job).to_dict()}


@mcp.tool()
def update_application_status(token: str, job_id: int, status: str) -> dict[str, Any]:
    """Update a saved job status: SAVED, APPLIED, INTERVIEW, OFFER, REJECTED or WITHDRAWN."""
    _authorized(token)
    allowed = {"SAVED", "APPLIED", "INTERVIEW", "OFFER", "REJECTED", "WITHDRAWN"}
    status = status.upper()
    if status not in allowed:
        raise ValueError(f"status must be one of {', '.join(sorted(allowed))}.")
    with db() as conn:
        cur = conn.execute("UPDATE jobs SET status=? WHERE id=?", (status, job_id))
        if not cur.rowcount:
            raise ValueError(f"Job {job_id} was not found.")
        row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        return {"job": to_job(row)}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
