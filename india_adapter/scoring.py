"""Evidence-based role scoring for India early-career software roles.

This module is an adapter layer; it does not replace the upstream AI Job Search
workflow. It deliberately avoids guessing when job-description evidence is absent.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import re
from typing import Iterable


@dataclass(frozen=True)
class CandidateEvidence:
    skills: frozenset[str]
    preferred_locations: frozenset[str]
    relevant_years: float | None = None


@dataclass(frozen=True)
class JobPosting:
    title: str
    company: str
    location: str
    description: str
    required_years: float | None = None
    source_url: str = ""
    posted_date: str = ""


@dataclass(frozen=True)
class Assessment:
    score: int
    decision: str
    matched_skills: tuple[str, ...]
    missing_skills: tuple[str, ...]
    flags: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


SKILL_ALIASES = {
    "spring boot": {"spring boot", "springboot"},
    "spring mvc": {"spring mvc"},
    "spring data jpa": {"spring data jpa", "jpa"},
    "hibernate": {"hibernate"},
    "java": {"java", "core java"},
    "sql": {"sql", "postgresql", "mysql"},
    "rest api": {"rest api", "restful api", "rest services"},
    "react": {"react", "react.js"},
    "node.js": {"node.js", "nodejs"},
    "docker": {"docker"},
    "aws": {"aws", "amazon web services"},
    "testing": {"junit", "mockito", "jest", "playwright", "unit testing"},
}

NON_SOFTWARE_TERMS = (
    "human resources", "hr generalist", "recruitment", "employee relations",
    "payroll", "talent acquisition", "employee engagement",
)

SENIOR_TERMS = re.compile(r"\b(senior|sr\.?|lead|staff|principal|architect|manager|director)\b", re.I)


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9.+#]+", " ", text.lower()).strip()


def _contains_any(text: str, terms: Iterable[str]) -> bool:
    normalized = _norm(text)
    return any(_norm(term) in normalized for term in terms)


def _candidate_skill_terms(skills: Iterable[str]) -> set[str]:
    terms: set[str] = set()
    for skill in skills:
        key = skill.lower().strip()
        terms.update(SKILL_ALIASES.get(key, {key}))
    return terms


def assess_job(candidate: CandidateEvidence, job: JobPosting) -> Assessment:
    """Score a posting using only explicit title/description evidence."""
    text = f"{job.title}\n{job.description}"
    candidate_terms = _candidate_skill_terms(candidate.skills)
    matched_canonical = {
        canonical
        for canonical, aliases in SKILL_ALIASES.items()
        if any(_contains_any(text, [alias]) for alias in aliases)
        and any(_contains_any(" ".join(candidate_terms), [alias]) for alias in aliases)
    }
    required_terms = {
        canonical
        for canonical, aliases in SKILL_ALIASES.items()
        if any(_contains_any(text, [alias]) for alias in aliases)
    }
    matched = sorted(matched_canonical)
    missing = sorted(required_terms - matched_canonical)
    flags: list[str] = []

    if _contains_any(job.description, NON_SOFTWARE_TERMS) and not _contains_any(
        job.description, ["software development", "software engineer", "developer", "programming", "coding"]
    ):
        flags.append("POSSIBLY_MISCLASSIFIED_NON_SOFTWARE_ROLE")

    if SENIOR_TERMS.search(job.title):
        flags.append("SENIORITY_MISMATCH_REVIEW")

    if job.required_years is not None and job.required_years >= 4:
        flags.append("EXPERIENCE_REQUIREMENT_4_PLUS")

    stack_score = min(35, round(35 * len(matched) / max(1, len(required_terms)))) if required_terms else 0
    experience_score = 20
    if job.required_years is not None:
        if job.required_years >= 4:
            experience_score = 4
        elif job.required_years > 3:
            experience_score = 10
    if candidate.relevant_years is not None and job.required_years is not None:
        if candidate.relevant_years < job.required_years:
            experience_score = min(experience_score, 8)

    backend_score = 15 if _contains_any(text, ["backend", "api", "microservices", "database", "server-side"]) else 6
    practices_score = 10 if _contains_any(text, ["testing", "git", "ci/cd", "docker", "aws"]) else 4
    location_score = 10 if _contains_any(job.location, candidate.preferred_locations) or "remote" in job.location.lower() else 5
    quality_score = 10 if job.description.strip() and job.source_url.startswith("http") else 3

    score = max(0, min(100, stack_score + experience_score + backend_score + practices_score + location_score + quality_score))
    if flags and "POSSIBLY_MISCLASSIFIED_NON_SOFTWARE_ROLE" in flags:
        score = min(score, 20)

    decision = "HIGH_PRIORITY" if score >= 80 else "GOOD_POTENTIAL" if score >= 65 else "STRETCH_REVIEW" if score >= 50 else "LOW_PRIORITY"
    if flags:
        decision = "MANUAL_REVIEW" if score >= 50 else "DO_NOT_PRIORITIZE"

    return Assessment(
        score=score,
        decision=decision,
        matched_skills=tuple(matched),
        missing_skills=tuple(missing),
        flags=tuple(flags),
    )
