# ChatGPT Job Hunter MCP integration

## What this adds
A Streamable HTTP MCP endpoint at `/mcp` on the existing Render service. The server exposes:
- `list_saved_jobs` — reads saved jobs from the existing database.
- `save_job` — saves a verified opportunity and checks duplicate title/company pairs.
- `assess_job_fit` — scores a job against the India-focused profile.
- `update_application_status` — updates a saved job's tracking status.

Every tool requires the same bearer secret held server-side as `JOB_HUNTER_API_TOKEN`. Never paste the secret into source control. The MCP tool schema accepts it as an input for this initial shared-token connection; use a unique private integration token and rotate it if exposed. A future OAuth rollout should replace this shared-token model for multi-user use.

## Render
Existing service start command:
```bash
uvicorn api.main:app --host 0.0.0.0 --port $PORT
```
This mounts MCP alongside FastAPI:
```bash
uvicorn api.main:app --host 0.0.0.0 --port $PORT
```
The FastAPI app imports and mounts the MCP ASGI app at `/mcp`. Keep `JOB_HUNTER_API_TOKEN` configured. No new service or paid plan is required.

## Connect in ChatGPT
1. Open https://chatgpt.com/plugins
2. Select **+** → **Add custom MCP server**.
3. Server URL: `https://job-hunter-api-g2u2.onrender.com/mcp`
4. Name: `Job Hunter`
5. Choose the token authentication option supported by the connection UI and provide the Job Hunter API token. If the UI does not support custom header configuration for this server, use the built-in connection authentication flow shown there; do not paste secrets into chat.
6. Review the permissions and create/install the plugin.
7. Start a new chat, type `@`, select Job Hunter, and test with:
   - "List my saved jobs."
   - "Assess this Java Spring Boot job description against my profile: ..."
   - "Save this verified job: ..."

## Safety / limitations
- This server does not crawl LinkedIn or bypass login, CAPTCHA, MFA, rate limits or access controls.
- Job discovery still needs permitted public sources or the connected TinyFish browser workflow.
- Tools prepare and track opportunities; they do not submit applications automatically.
- SQLite on Render's ephemeral filesystem is not durable across instance replacement/redeploy. Move to persistent disk or managed Postgres before relying on long-term records.
