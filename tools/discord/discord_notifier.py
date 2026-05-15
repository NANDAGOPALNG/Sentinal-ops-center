import logging
from typing import Any

import httpx

from shared.config.settings import settings

logger = logging.getLogger(__name__)


async def send_discord_notification(
    incident_id: str,
    event_type: str,
    status: str,
    payload: dict[str, Any],
    plan: list[str] | None,
    findings: dict[str, Any],
    fix_proposal: str | None,
) -> dict[str, Any]:
    if not settings.discord_webhook_url:
        return {
            "sent": False,
            "reason": "DISCORD_WEBHOOK_URL is missing.",
        }

    repository = _repository_name(payload)
    validation = findings.get("validation") or {}
    github = findings.get("github") or {}

    content = (
        "**Sentinal OpsCenter incident ready for review**\n"
        f"- Incident: `{incident_id}`\n"
        f"- Event: `{event_type}`\n"
        f"- Repository: `{repository or github.get('repository') or 'unknown'}`\n"
        f"- Status: `{status}`\n"
        f"- Plan: `{', '.join(plan or []) or 'none'}`\n"
        f"- Validation confidence: `{validation.get('confidence', 'unknown')}`\n"
        f"- Next action: review fix proposal and validation plan in OpsCenter."
    )

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(settings.discord_webhook_url, json={"content": content})
        response.raise_for_status()

    logger.info("Discord notification sent for incident %s", incident_id)
    return {
        "sent": True,
        "channel": "discord",
        "message": "Incident summary sent to Discord.",
    }


def _repository_name(payload: dict[str, Any]) -> str:
    repository = payload.get("repository")
    if isinstance(repository, str):
        return repository
    if isinstance(repository, dict):
        return repository.get("full_name") or repository.get("name") or ""
    return str(payload.get("repo") or "")
