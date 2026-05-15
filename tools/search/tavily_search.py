import logging
from typing import Any

import httpx

from shared.config.settings import settings

logger = logging.getLogger(__name__)

TAVILY_SEARCH_URL = "https://api.tavily.com/search"


async def tavily_search(query: str, max_results: int = 3) -> dict[str, Any]:
    if not settings.tavily_api_key:
        return {
            "query": query,
            "answer": None,
            "results": [],
            "skipped": True,
            "reason": "TAVILY_API_KEY is missing.",
        }

    payload = {
        "query": query,
        "search_depth": "basic",
        "topic": "general",
        "include_answer": True,
        "include_raw_content": False,
        "max_results": max_results,
    }
    headers = {
        "Authorization": f"Bearer {settings.tavily_api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(TAVILY_SEARCH_URL, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()

    return {
        "query": query,
        "answer": data.get("answer"),
        "results": [
            {
                "title": result.get("title"),
                "url": result.get("url"),
                "content": result.get("content"),
                "score": result.get("score"),
            }
            for result in data.get("results", [])
        ],
        "skipped": False,
    }
