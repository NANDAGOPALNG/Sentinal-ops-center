import json
import logging
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from shared.config.settings import settings

logger = logging.getLogger(__name__)


class ValidatorAgent:
    def __init__(self) -> None:
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.1,
            max_retries=2,
            timeout=40,
        )

    async def create_validation_plan(
        self,
        event_type: str,
        payload: dict[str, Any],
        plan: list[str] | None,
        findings: dict[str, Any],
        fix_proposal: str | None,
    ) -> dict[str, Any]:
        context = {
            "event_type": event_type,
            "payload": payload,
            "plan": plan or [],
            "research_summary": findings.get("summary"),
            "github": self._compact_github(findings.get("github") or {}),
            "fix_proposal": fix_proposal,
        }

        messages = [
            SystemMessage(
                content=(
                    "You are a read-only SRE validation planner. Return only valid JSON with "
                    "keys: commands, expected_signals, rollback_notes, confidence, summary. "
                    "commands must be a list of safe commands or checks a human can run. "
                    "Do not claim that commands were executed."
                )
            ),
            HumanMessage(content=json.dumps(context, indent=2)),
        ]

        try:
            response = await self.llm.ainvoke(messages)
            report = json.loads(self._extract_json(str(response.content)))
            return self._normalize_report(report)
        except Exception as exc:
            logger.warning("Validation plan generation fell back to template: %s", exc)
            return self._fallback_report(context)

    def _extract_json(self, content: str) -> str:
        text = content.strip()
        fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL)
        if fenced:
            return fenced.group(1).strip()

        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start : end + 1]

        return text

    def _compact_github(self, github: dict[str, Any]) -> dict[str, Any]:
        return {
            "available": github.get("available"),
            "repository": github.get("repository"),
            "branch": github.get("branch"),
            "recent_runs": github.get("recent_runs", [])[:3],
            "recent_commits": github.get("recent_commits", [])[:3],
            "open_issues": github.get("open_issues", [])[:3],
        }

    def _normalize_report(self, report: dict[str, Any]) -> dict[str, Any]:
        commands = report.get("commands")
        expected_signals = report.get("expected_signals")
        rollback_notes = report.get("rollback_notes")

        return {
            "summary": str(report.get("summary") or "Validation plan generated."),
            "commands": commands if isinstance(commands, list) else [],
            "expected_signals": expected_signals if isinstance(expected_signals, list) else [],
            "rollback_notes": str(rollback_notes or "Revert the workflow/config change if validation fails."),
            "confidence": str(report.get("confidence") or "medium"),
            "executed": False,
        }

    def _fallback_report(self, context: dict[str, Any]) -> dict[str, Any]:
        return {
            "summary": "Read-only validation plan generated from the proposed remediation.",
            "commands": [
                "uv sync --locked --link-mode=copy",
                "uv run python -m compileall apps agents workflows shared tools",
                "uv run python test_workflow.py",
                "Re-run the failed GitHub Actions workflow on the same branch.",
            ],
            "expected_signals": [
                "Dependency installation completes without timeout.",
                "Local import/compile checks pass.",
                "Workflow status reaches fix_proposed or validated_plan with error=None.",
                "GitHub Actions run completes successfully.",
            ],
            "rollback_notes": "Revert the CI timeout/configuration change if dependency installation still fails or runtime increases too much.",
            "confidence": "medium",
            "executed": False,
        }
