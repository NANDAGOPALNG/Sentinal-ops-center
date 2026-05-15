import logging
import uuid

from apps.api.db.crud import create_workflow, update_workflow
from apps.api.db.database import AsyncSessionLocal
from shared.schemas.workflow import WorkflowState
from workflows.incident_graph import build_workflow

logger = logging.getLogger(__name__)


async def run_incident_workflow(event_type: str, payload: dict) -> WorkflowState:
    incident_id = str(uuid.uuid4())
    state = WorkflowState(
        incident_id=incident_id,
        event_type=event_type,
        payload=payload,
        status="started",
    )

    async with AsyncSessionLocal() as db:
        await create_workflow(db, state)

    graph = build_workflow()

    try:
        final_state = await graph.ainvoke(state.model_dump())
        final_state_obj = WorkflowState(**final_state)

        async with AsyncSessionLocal() as db:
            await update_workflow(db, final_state_obj)

        logger.info("Workflow completed for incident %s", incident_id)
        return final_state_obj
    except Exception as exc:
        logger.exception("Workflow failed for %s: %s", incident_id, exc)
        state.status = "failed"
        state.error = str(exc)
        async with AsyncSessionLocal() as db:
            await update_workflow(db, state)
        return state
