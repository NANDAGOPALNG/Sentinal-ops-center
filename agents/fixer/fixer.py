import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from shared.config.settings import settings

logger = logging.getLogger(__name__)


class FixProposalAgent:
    def __init__(self) -> None:
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.2,
            max_retries=2,
            timeout=40,
        )

    async def propose_fix(
        self,
        event_type: str,
        payload: dict[str, Any],
        plan: list[str] | None,
        findings: dict[str, Any],
    ) -> str:
        context = {
            "event_type": event_type,
            "payload": payload,
            "plan": plan or [],
            "research_summary": findings.get("summary"),
            "research_sources": self._source_titles(findings.get("sources") or []),
            "github": self._compact_github(findings.get("github") or {}),
        }

        messages = [
            SystemMessage(
                content=(
                    "You are an SRE fix proposal agent. Produce a practical human-readable "
                    "fix proposal. Do not claim to have changed files. Do not create a PR. "
                    "Keep the response concise and actionable with these sections: "
                    "Likely Cause, Recommended Fix, Files To Inspect, Validation Plan, Risk."
                )
            ),
            HumanMessage(content=json.dumps(context, indent=2)),
        ]

        try:
            response = await self.llm.ainvoke(messages)
            proposal = str(response.content).strip()
            return proposal or self._fallback_proposal(context)
        except Exception as exc:
            logger.exception("Fix proposal generation failed: %s", exc)
            return self._fallback_proposal(context)

    def _source_titles(self, sources: list[dict[str, Any]]) -> list[str]:
        return [
            str(source.get("title") or source.get("url"))
            for source in sources[:3]
            if source.get("title") or source.get("url")
        ]

    def _compact_github(self, github: dict[str, Any]) -> dict[str, Any]:
        return {
            "available": github.get("available"),
            "repository": github.get("repository"),
            "branch": github.get("branch"),
            "recent_runs": github.get("recent_runs", [])[:3],
            "recent_commits": github.get("recent_commits", [])[:3],
            "open_issues": github.get("open_issues", [])[:3],
            "reason": github.get("reason"),
        }

    def _fallback_proposal(self, context: dict[str, Any]) -> str:
        summary = context.get("payload", {}).get("summary") or "The incident needs investigation."
        return (
            "Likely Cause\n"
            f"- {summary}\n\n"
            "Recommended Fix\n"
            "- Inspect the failing workflow logs and dependency install step.\n"
            "- Increase install timeout or reduce dependency install latency if timeout is confirmed.\n"
            "- Check recent commits for CI or dependency changes.\n\n"
            "Files To Inspect\n"
            "- .github/workflows/*.yml\n"
            "- pyproject.toml\n"
            "- uv.lock\n\n"
            "Validation Plan\n"
            "- Re-run the failed workflow on the same branch.\n"
            "- Confirm dependency installation completes within the timeout.\n\n"
            "Risk\n"
            "- Low for timeout/config-only changes; medium if dependency versions are changed."
        )
