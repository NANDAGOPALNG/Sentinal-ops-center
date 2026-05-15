from typing import Any

from pydantic import BaseModel, Field


class WorkflowState(BaseModel):
    incident_id: str
    event_type: str
    payload: dict[str, Any]
    plan: list[str] | None = None
    current_action: str | None = None
    findings: dict[str, Any] = Field(default_factory=dict)
    fix_proposal: str | None = None
    validation_result: bool | None = None
    retry_count: int = 0
    status: str = "started"
    error: str | None = None
    trace_id: str | None = None
