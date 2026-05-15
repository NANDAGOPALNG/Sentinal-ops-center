import logging
from typing import Any

import httpx

from shared.config.settings import settings

logger = logging.getLogger(__name__)

GITHUB_API_URL = "https://api.github.com"


class GitHubClient:
    def __init__(self) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "sentinal-opscenter",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        self.headers = headers

    async def collect_repository_context(
        self,
        repository: str,
        branch: str | None = None,
        workflow_name: str | None = None,
    ) -> dict[str, Any]:
        if not repository or "/" not in repository:
            return {
                "available": False,
                "reason": "Payload did not include a repository in owner/name format.",
            }

        repo = repository.strip()
        async with httpx.AsyncClient(
            base_url=GITHUB_API_URL,
            headers=self.headers,
            timeout=20,
            follow_redirects=True,
        ) as client:
            repo_data = await self._get(client, f"/repos/{repo}")
            if repo_data.get("error"):
                return {
                    "available": False,
                    "repository": repo,
                    "reason": repo_data["error"],
                    "status_code": repo_data.get("status_code"),
                }

            runs = await self._get(
                client,
                f"/repos/{repo}/actions/runs",
                params=self._without_none({"branch": branch, "per_page": 5}),
            )
            commits = await self._get(
                client,
                f"/repos/{repo}/commits",
                params=self._without_none({"sha": branch, "per_page": 5}),
            )
            issues = await self._get(
                client,
                f"/repos/{repo}/issues",
                params={"state": "open", "per_page": 5},
            )

        return {
            "available": True,
            "repository": repo,
            "branch": branch,
            "workflow": workflow_name,
            "repo": self._shape_repo(repo_data),
            "recent_runs": self._shape_runs(runs, workflow_name),
            "recent_commits": self._shape_commits(commits),
            "open_issues": self._shape_issues(issues),
        }

    async def _get(
        self,
        client: httpx.AsyncClient,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any] | list[Any]:
        try:
            response = await client.get(path, params=params)
            if response.status_code >= 400:
                logger.warning("GitHub API returned %s for %s", response.status_code, path)
                return {
                    "error": self._error_message(response),
                    "status_code": response.status_code,
                }
            return response.json()
        except httpx.HTTPError as exc:
            logger.warning("GitHub API request failed for %s: %s", path, exc)
            return {"error": str(exc)}

    def _error_message(self, response: httpx.Response) -> str:
        try:
            data = response.json()
            message = data.get("message")
            if message:
                return message
        except ValueError:
            pass
        return response.text[:300] or f"HTTP {response.status_code}"

    def _without_none(self, data: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in data.items() if value}

    def _shape_repo(self, data: dict[str, Any] | list[Any]) -> dict[str, Any]:
        if not isinstance(data, dict) or data.get("error"):
            return {}
        return {
            "full_name": data.get("full_name"),
            "default_branch": data.get("default_branch"),
            "html_url": data.get("html_url"),
            "description": data.get("description"),
            "open_issues_count": data.get("open_issues_count"),
            "pushed_at": data.get("pushed_at"),
        }

    def _shape_runs(
        self,
        data: dict[str, Any] | list[Any],
        workflow_name: str | None,
    ) -> list[dict[str, Any]]:
        if not isinstance(data, dict):
            return []

        runs = data.get("workflow_runs", [])
        if workflow_name:
            workflow_lower = workflow_name.lower()
            preferred = [
                run for run in runs
                if workflow_lower in str(run.get("name", "")).lower()
            ]
            runs = preferred or runs

        return [
            {
                "name": run.get("name"),
                "status": run.get("status"),
                "conclusion": run.get("conclusion"),
                "event": run.get("event"),
                "branch": run.get("head_branch"),
                "created_at": run.get("created_at"),
                "html_url": run.get("html_url"),
            }
            for run in runs[:5]
        ]

    def _shape_commits(self, data: dict[str, Any] | list[Any]) -> list[dict[str, Any]]:
        if not isinstance(data, list):
            return []
        return [
            {
                "sha": commit.get("sha", "")[:7],
                "message": commit.get("commit", {}).get("message", "").splitlines()[0],
                "author": commit.get("commit", {}).get("author", {}).get("name"),
                "date": commit.get("commit", {}).get("author", {}).get("date"),
                "html_url": commit.get("html_url"),
            }
            for commit in data[:5]
        ]

    def _shape_issues(self, data: dict[str, Any] | list[Any]) -> list[dict[str, Any]]:
        if not isinstance(data, list):
            return []
        issues = [issue for issue in data if "pull_request" not in issue]
        return [
            {
                "number": issue.get("number"),
                "title": issue.get("title"),
                "state": issue.get("state"),
                "created_at": issue.get("created_at"),
                "html_url": issue.get("html_url"),
            }
            for issue in issues[:5]
        ]
