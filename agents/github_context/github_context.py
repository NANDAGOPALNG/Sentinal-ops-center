import logging
from typing import Any

from tools.github.github_client import GitHubClient

logger = logging.getLogger(__name__)


class GitHubContextCollector:
    def __init__(self) -> None:
        self.client = GitHubClient()

    async def collect(self, payload: dict[str, Any]) -> dict[str, Any]:
        repository = self._extract_repository(payload)
        branch = self._extract_branch(payload)
        workflow = self._extract_workflow(payload)

        context = await self.client.collect_repository_context(
            repository=repository,
            branch=branch,
            workflow_name=workflow,
        )
        logger.info("GitHub context collected for repository %s", repository or "unknown")
        return context

    def _extract_repository(self, payload: dict[str, Any]) -> str:
        repository = payload.get("repository")
        if isinstance(repository, str):
            return repository
        if isinstance(repository, dict):
            return repository.get("full_name") or repository.get("name") or ""
        return payload.get("repo") or ""

    def _extract_branch(self, payload: dict[str, Any]) -> str | None:
        workflow_run = payload.get("workflow_run")
        if isinstance(workflow_run, dict):
            branch = workflow_run.get("head_branch")
            if branch:
                return branch
        return payload.get("branch") or payload.get("ref_name")

    def _extract_workflow(self, payload: dict[str, Any]) -> str | None:
        workflow_run = payload.get("workflow_run")
        if isinstance(workflow_run, dict):
            name = workflow_run.get("name")
            if name:
                return name
        return payload.get("workflow")
