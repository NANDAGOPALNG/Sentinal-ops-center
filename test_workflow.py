import asyncio
import sys
import time

import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


async def main() -> None:
    payload = {
        "event": "github.workflow_run.failed",
        "data": {
            "repository": "langchain-ai/langgraph",
            "workflow": "CI",
            "branch": "main",
            "summary": "The CI pipeline failed after a dependency install step timed out.",
        },
    }

    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=30) as client:
        health = await client.get("/health")
        print("health:", health.json())

        webhook = await client.post("/webhook", json=payload)
        print("webhook:", webhook.json())

        for _ in range(12):
            await asyncio.sleep(2)
            workflows = (await client.get("/workflows", params={"limit": 5})).json()
            print("workflows:", workflows)
            if workflows and workflows[0]["status"] in {"notification_sent", "notification_skipped", "failed"}:
                break


if __name__ == "__main__":
    started = time.perf_counter()
    asyncio.run(main())
    print(f"done in {time.perf_counter() - started:.1f}s")
