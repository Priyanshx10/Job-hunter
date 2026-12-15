# Connect Job Hunter to ChatGPT

This repository provides two integration surfaces:

1. The in-app assistant API: `POST /v1/chat`.
2. ChatGPT Actions: import `openapi/chatgpt-actions.yaml` into a custom GPT to list jobs, assess job fit, save a job, and update application status.

## Deploy the API

The API is a FastAPI service. Deploy it to a Python-capable host (Render is a straightforward option) with:
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
- Environment variables:
  - `JOB_HUNTER_API_TOKEN`: generate a long random secret; use it as the ChatGPT Action bearer token.
  - `OPENAI_API_KEY`: optional; enables the embedded assistant endpoint.
  - `OPENAI_MODEL`: optional; defaults to `gpt-4.1-mini`.
  - `JOB_HUNTER_DB`: optional; point this at a persistent disk path. Without a persistent disk, SQLite data may be lost on redeploy.
  - `CORS_ORIGINS`: comma-separated trusted frontend origins.

Do not put any secret in the browser bundle, GitHub, or the OpenAPI document.

## Connect a custom GPT

1. In ChatGPT, create a custom GPT and open its Actions configuration.
2. Import `openapi/chatgpt-actions.yaml`.
3. Replace the server URL placeholder with the deployed API origin.
4. Configure Authentication as API Key → Bearer, and paste the value of `JOB_HUNTER_API_TOKEN`.
5. Save and test `healthCheck`, `assessJobFit`, `saveJob`, and `listSavedJobs`.

This creates a ChatGPT GPT that can call Job Hunter. It does not automatically inject tools into every existing ChatGPT conversation. Availability of custom GPTs and Actions depends on the user's ChatGPT plan and workspace settings.

## Current scope and limitations

- Job records are stored in SQLite. Use a persistent disk for production.
- Fit assessment reuses the repository's deterministic India scoring adapter.
- The embedded chat endpoint is a text assistant and does not yet have permission to mutate jobs or generate PDF resumes.
- ChatGPT Actions expose saved-job operations and assessment; every write is an explicit tool call.
- Do not add private CVs, phone numbers, email addresses, or API tokens to this public repository.
- No job scraping, LinkedIn login automation, or unattended job applications are included.
