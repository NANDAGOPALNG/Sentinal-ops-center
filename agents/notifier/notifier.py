from typing import Any

from tools.discord.discord_notifier import send_discord_notification


class NotifierAgent:
    async def notify(
        self,
        incident_id: str,
        event_type: str,
        status: str,
        payload: dict[str, Any],
        plan: list[str] | None,
        findings: dict[str, Any],
        fix_proposal: str | None,
    ) -> dict[str, Any]:
        return await send_discord_notification(
            incident_id=incident_id,
            event_type=event_type,
            status=status,
            payload=payload,
            plan=plan,
            findings=findings,
            fix_proposal=fix_proposal,
        )
