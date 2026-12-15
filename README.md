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


## API and ChatGPT integration (initial implementation)

A FastAPI service and embedded assistant page now live in `api/` and `web/`.
- `GET /health`: health check.
- `GET/POST /v1/jobs`: list and save job postings.
- `PATCH /v1/jobs/{id}`: update an application status.
- `POST /v1/jobs/assess`: run the India fit-scoring adapter.
- `POST /v1/chat`: server-side assistant endpoint (requires `OPENAI_API_KEY`).
- `openapi/chatgpt-actions.yaml`: importable Actions contract for a custom GPT.

Run locally:
```bash
pip install -r requirements.txt
set JOB_HUNTER_API_TOKEN=replace-with-a-long-random-secret
set OPENAI_API_KEY=your-key
uvicorn api.main:app --reload
```
On PowerShell, use `$env:JOB_HUNTER_API_TOKEN="..."` and `$env:OPENAI_API_KEY="..."` instead of `set`.

See [ChatGPT connection and deployment instructions](docs/chatgpt-connection.md) and the new [Remote MCP connection guide](docs/chatgpt-mcp.md). The authenticated MCP endpoint is served at `/mcp` for ChatGPT plugin connections. The API is deployed on Render at https://job-hunter-api-g2u2.onrender.com. The ChatGPT Actions OpenAPI file is configured for this URL. Import `openapi/chatgpt-actions.yaml` into a custom GPT and configure Bearer authentication with the same `JOB_HUNTER_API_TOKEN` set on Render. Actions are available to that configured GPT; they do not automatically attach to every ordinary ChatGPT conversation. The Render service still requires `JOB_HUNTER_API_TOKEN` and `OPENAI_API_KEY` to be configured before authenticated endpoints and AI chat work. See `.env.example` for variable names and safe local setup. Never commit `.env` or real secrets. SQLite on Render's ephemeral filesystem is not durable across instance replacement/redeploy; use a persistent disk or managed Postgres before relying on saved jobs.
