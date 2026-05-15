import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from apps.api.db.crud import get_all_workflows
from apps.api.db.database import AsyncSessionLocal, init_db
from apps.api.services.workflow_executor import run_incident_workflow

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("sentinal-api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Sentinal OpsCenter API")
    await init_db()
    yield
    logger.info("Shutting down Sentinal OpsCenter API")


app = FastAPI(
    title="Sentinal OpsCenter API",
    description="Autonomous AI Incident Resolution",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class WebhookPayload(BaseModel):
    event: str
    data: dict[str, Any]


@app.get("/health")
async def health_check() -> dict[str, str]:
    logger.info("Health check called")
    return {"status": "alive", "service": "sentinal-opscenter"}


@app.post("/webhook")
async def receive_webhook(payload: WebhookPayload, request: Request) -> dict[str, str]:
    logger.info("Received webhook: %s from %s", payload.event, request.client.host if request.client else "unknown")
    asyncio.create_task(run_incident_workflow(payload.event, payload.data))
    return {"status": "accepted", "event": payload.event}


@app.get("/workflows")
async def list_workflows(limit: int = 10) -> list[dict[str, Any]]:
    async with AsyncSessionLocal() as db:
        workflows = await get_all_workflows(db, limit=limit)
        return [
            {
                "id": workflow.id,
                "status": workflow.status,
                "event_type": workflow.event_type,
                "plan": workflow.plan,
                "findings": workflow.findings,
                "fix_proposal": workflow.fix_proposal,
                "current_step": workflow.current_step,
                "error": workflow.error,
                "created_at": workflow.created_at.isoformat(),
            }
            for workflow in workflows
        ]


if __name__ == "__main__":
    uvicorn.run("apps.api.main:app", host="0.0.0.0", port=8000, reload=True)
