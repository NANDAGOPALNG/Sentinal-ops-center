from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.incident import IncidentWorkflow
from shared.schemas.workflow import WorkflowState


async def create_workflow(db: AsyncSession, state: WorkflowState) -> IncidentWorkflow:
    incident = IncidentWorkflow(
        id=state.incident_id,
        event_type=state.event_type,
        payload=state.payload,
        status=state.status,
        plan=state.plan,
        findings=state.findings,
        fix_proposal=state.fix_proposal,
        current_step=state.current_action,
        error=state.error,
        retry_count=state.retry_count,
    )
    db.add(incident)
    await db.commit()
    await db.refresh(incident)
    return incident


async def update_workflow(db: AsyncSession, state: WorkflowState) -> IncidentWorkflow | None:
    incident = await db.get(IncidentWorkflow, state.incident_id)
    if incident is None:
        return None

    incident.status = state.status
    incident.plan = state.plan
    incident.findings = state.findings
    incident.fix_proposal = state.fix_proposal
    incident.current_step = state.current_action
    incident.error = state.error
    incident.retry_count = state.retry_count
    await db.commit()
    await db.refresh(incident)
    return incident


async def get_all_workflows(db: AsyncSession, limit: int = 10) -> list[IncidentWorkflow]:
    result = await db.execute(
        select(IncidentWorkflow)
        .order_by(IncidentWorkflow.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
