import logging
from typing import Any

from tools.search.tavily_search import tavily_search

logger = logging.getLogger(__name__)


class ResearcherAgent:
    async def research_incident(
        self,
        event_type: str,
        payload: dict[str, Any],
        plan: list[str] | None,
    ) -> dict[str, Any]:
        plan_steps = plan or []
        query = self._build_query(event_type, payload, plan_steps)

        search_data = await tavily_search(query=query, max_results=3)
        sources = search_data.get("results", [])
        summary = search_data.get("answer") or self._summarize_sources(sources)

        logger.info("Research completed for %s with %s sources", event_type, len(sources))
        return {
            "query": query,
            "summary": summary,
            "sources": sources,
            "skipped": search_data.get("skipped", False),
            "reason": search_data.get("reason"),
            "requested_by_plan": "search_web" in plan_steps,
        }

    def _build_query(self, event_type: str, payload: dict[str, Any], plan: list[str]) -> str:
        summary = payload.get("summary") or payload.get("message") or payload.get("error") or str(payload)
        repository = payload.get("repository", "")
        workflow = payload.get("workflow", "")
        return (
            f"SRE incident troubleshooting {event_type} {repository} {workflow}: "
            f"{summary}. Planned actions: {', '.join(plan)}"
        ).strip()

    def _summarize_sources(self, sources: list[dict[str, Any]]) -> str:
        if not sources:
            return "No relevant sources returned by search."
        top_titles = [source.get("title") for source in sources if source.get("title")]
        return "Useful references found: " + "; ".join(top_titles[:3])
