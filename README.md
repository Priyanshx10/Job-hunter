# Job-hunter — India-first AI job search

An India-focused adaptation of [AI Job Search](https://github.com/ai-job-search-dev/ai-job-search), the upstream open-source job-search workflow originally associated with Mads Lorentzen. The upstream project remains the engine; this repository adds India-specific candidate configuration and operating policy.

## Direction
- Core engine: upstream AI Job Search workflows for discovery, ranking, application preparation, interview preparation, and reporting.
- India layer: Indian job-market search terms, cities, role filters, and source policies.
- Candidate focus: Java backend, Spring Boot, Software Engineer I, Associate Software Engineer, and relevant full-stack roles.
- Application safety: tailored documents are drafts; the candidate reviews and submits each application.

## Repository status
This commit establishes the India adaptation layer. The complete upstream engine must be integrated from its source repository in a separate, tested import step. This README does not claim the upstream source has already been vendored.

## Configuration
See `config/india/` for candidate profile boundaries, search queries, scoring rubric, and application policy. See `jobs/` for initial leads that still require full job-description verification.

## Privacy and integrity
- Never commit private CVs, phone numbers, email addresses, credentials, or generated candidate documents to this public repository.
- Do not invent candidate experience or skills. Verify all dates and education details against the latest source CV.
- LanceSoft recruiting work must remain accurately described as recruiting, not software engineering.
- Do not bypass LinkedIn login, CAPTCHA, MFA, rate limits, or access controls.
- Only mark an application submitted after candidate confirmation.

## Upstream and license
Upstream: https://github.com/ai-job-search-dev/ai-job-search  
Preserve upstream LICENSE and attribution when integrating its code. India-specific files in this repository are original configuration content.
