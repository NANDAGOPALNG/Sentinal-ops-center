# Sentinal OpsCenter

Autonomous multi-agent SRE workflow platform for incident response demos.

Sentinal OpsCenter receives an operational incident, plans an investigation, researches likely causes, collects GitHub context, proposes a fix, creates a validation plan, sends a Discord notification, and displays the full workflow in a Streamlit dashboard.

## Current Workflow

```text
Webhook/manual trigger
  -> Planner Agent
  -> Research Agent
  -> GitHub Context Collector
  -> Fix Proposal Agent
  -> Validator Agent
  -> Discord Notifier
  -> Dashboard review
```

The system is intentionally read-only for code changes right now. It proposes fixes and validation steps but does not modify files or create pull requests. That keeps the hackathon demo reliable.

## Stack

- FastAPI
- LangGraph
- SQLite with async SQLAlchemy
- Streamlit
- Groq API
- Tavily Search API
- GitHub API
- Discord webhook
- uv
- Docker/Render-ready backend

## Setup

```powershell
cd C:\dev\sentinal-opscenter
uv sync --link-mode=copy
copy .env.example .env
notepad .env
```

Fill in at least:

```env
GROQ_API_KEY=
TAVILY_API_KEY=
GITHUB_TOKEN=
```

Optional:

```env
DISCORD_WEBHOOK_URL=
OMIUM_API_KEY=
```

On Windows, `--link-mode=copy` avoids hardlink issues with uv and cloud-backed folders.

## Run Locally

Terminal 1:

```powershell
cd C:\dev\sentinal-opscenter
uv run uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
cd C:\dev\sentinal-opscenter
uv run streamlit run apps/dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

Open:

```text
http://127.0.0.1:8501
```

## Test Workflow

With the API running:

```powershell
uv run python test_workflow.py
```

Expected final status:

```text
notification_sent
```

If Discord is not configured:

```text
notification_skipped
```

Both are valid terminal states.

## API Endpoints

```text
GET  /health
POST /webhook
GET  /workflows?limit=10
```

Example webhook payload:

```json
{
  "event": "github.workflow_run.failed",
  "data": {
    "repository": "langchain-ai/langgraph",
    "workflow": "CI",
    "branch": "main",
    "summary": "The CI pipeline failed after a dependency install step timed out."
  }
}
```

## Demo Script

1. Open the dashboard.
2. Click **Trigger Test Incident**.
3. Watch the status progress to `notification_sent` or `notification_skipped`.
4. Expand:
   - Planner output
   - Fix proposal
   - Research findings
   - GitHub context
   - Validation plan
   - Notification
5. Explain that Omium is optional and the current demo uses SQLite-backed workflow state as the reliable local timeline.

## Omium Note

The original architecture includes Omium tracing. The current implementation keeps tracing optional because an Omium API key is not available. The demo still preserves inspectability through persistent workflow state in SQLite and dashboard timeline sections.

If `OMIUM_API_KEY` becomes available later, the `tools/tracing/` module can be wired into each graph node without changing the core workflow.

## Windows Notes

If port 8000 is already in use:

```powershell
Get-NetTCPConnection -LocalPort 8000
Stop-Process -Id <OwningProcess> -Force
```

If uv hits hardlink errors:

```powershell
uv sync --link-mode=copy
```

## Safety

Do not commit `.env`. Rotate any token that appears in screenshots, terminal output, recordings, or chat logs.
