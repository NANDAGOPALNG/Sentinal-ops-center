# tools/tracing/omium_tracer.py
import logging
from omium import Omium
from shared.config.settings import settings

logger = logging.getLogger(__name__)

_omium = None

def get_omium():
    global _omium
    if _omium is None and settings.omium_api_key:
        _omium = Omium(api_key=settings.omium_api_key, project=settings.omium_project)
    return _omium

async def trace_workflow_start(incident_id: str, event_type: str):
    om = get_omium()
    if om:
        om.event(name="workflow_start", properties={"incident_id": incident_id, "event_type": event_type})

async def trace_workflow_end(incident_id: str, status: str):
    om = get_omium()
    if om:
        om.event(name="workflow_end", properties={"incident_id": incident_id, "status": status})