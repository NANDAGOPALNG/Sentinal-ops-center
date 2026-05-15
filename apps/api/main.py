# apps/api/main.py
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# ---------------------------
# Structured logging setup
# ---------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("sentinal-api")

# ---------------------------
# Lifespan (for DB init etc.)
# ---------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create SQLite tables (placeholder)
    logger.info("Starting Sentinal OpsCenter API")
    from apps.api.db.database import init_db
    await init_db()
    yield
    # Shutdown: close connections, etc.
    logger.info("Shutting down Sentinal OpsCenter API")

# ---------------------------
# FastAPI app
# ---------------------------
app = FastAPI(
    title="Sentinal OpsCenter API",
    description="Autonomous AI Incident Resolution",
    version="0.1.0",
    lifespan=lifespan,
)

# Allow Streamlit dashboard to call this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------
# Health check endpoint
# ---------------------------
@app.get("/health")
async def health_check() -> Dict[str, str]:
    logger.info("Health check called")
    return {"status": "alive", "service": "sentinal-opscenter"}

# ---------------------------
# Webhook endpoint (placeholder)
# ---------------------------
class WebhookPayload(BaseModel):
    event: str
    data: Dict[str, Any]

@app.post("/webhook")
async def receive_webhook(payload: WebhookPayload, request: Request):
    """
    Async webhook route for GitHub / alert managers.
    Will trigger LangGraph workflows in Iteration 2+.
    """
    logger.info(f"Received webhook: {payload.event}")
    # TODO: queue workflow (Iteration 2)
    return {"status": "accepted", "event": payload.event}

# ---------------------------
# For local run (not used in Docker, but helpful for debug)
# ---------------------------
if __name__ == "__main__":
    uvicorn.run("apps.api.main:app", host="0.0.0.0", port=8000, reload=True)