import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from shared.config.settings import settings

logger = logging.getLogger(__name__)

ALLOWED_ACTIONS = {"search_web", "search_logs", "propose_fix", "run_validation", "create_pr"}
DEFAULT_PLAN = ["search_logs", "search_web", "propose_fix"]


class PlannerAgent:
    def __init__(self):
        if not settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is missing. Add it to .env before running Iteration 2.")

        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.2,
            max_retries=2,
            timeout=30,
        )

    async def create_plan(self, incident_description: str) -> list[str]:
        """Generate a small JSON action plan for the incident."""
        messages = [
            SystemMessage(
                content=(
                    "You are an SRE planner. Return only a JSON array of action names. "
                    "Allowed actions: search_web, search_logs, propose_fix, run_validation, create_pr."
                )
            ),
            HumanMessage(content=f"Incident:\n{incident_description}"),
        ]
        response = await self.llm.ainvoke(messages)
        content = response.content.strip()

        try:
            plan = json.loads(content)
        except json.JSONDecodeError:
            logger.warning("Planner returned non-JSON content: %s", content)
            return DEFAULT_PLAN

        if not isinstance(plan, list):
            return DEFAULT_PLAN

        clean_plan = [step for step in plan if isinstance(step, str) and step in ALLOWED_ACTIONS]
        return clean_plan or DEFAULT_PLAN
