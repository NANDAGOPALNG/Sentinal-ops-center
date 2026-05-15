import logging

from langgraph.graph import END, StateGraph

from agents.fixer.fixer import FixProposalAgent
from agents.github_context.github_context import GitHubContextCollector
from agents.notifier.notifier import NotifierAgent
from agents.planner.planner import PlannerAgent
from agents.researcher.researcher import ResearcherAgent
from agents.validator.validator import ValidatorAgent
from shared.schemas.workflow import WorkflowState

logger = logging.getLogger(__name__)

planner: PlannerAgent | None = None
researcher: ResearcherAgent | None = None
github_context: GitHubContextCollector | None = None
fixer: FixProposalAgent | None = None
validator: ValidatorAgent | None = None
notifier: NotifierAgent | None = None


def get_planner() -> PlannerAgent:
    global planner
    if planner is None:
        planner = PlannerAgent()
    return planner


def get_researcher() -> ResearcherAgent:
    global researcher
    if researcher is None:
        researcher = ResearcherAgent()
    return researcher


def get_github_context() -> GitHubContextCollector:
    global github_context
    if github_context is None:
        github_context = GitHubContextCollector()
    return github_context


def get_fixer() -> FixProposalAgent:
    global fixer
    if fixer is None:
        fixer = FixProposalAgent()
    return fixer


def get_validator() -> ValidatorAgent:
    global validator
    if validator is None:
        validator = ValidatorAgent()
    return validator


def get_notifier() -> NotifierAgent:
    global notifier
    if notifier is None:
        notifier = NotifierAgent()
    return notifier


async def planner_node(state: WorkflowState | dict) -> dict:
    """Analyze incident and create a plan."""
    current_state = WorkflowState.model_validate(state)
    incident_text = f"Event: {current_state.event_type}\nData: {current_state.payload}"
    plan = await get_planner().create_plan(incident_text)
    logger.info("Plan created for incident %s: %s", current_state.incident_id, plan)
    return {
        "plan": plan,
        "status": "planned",
        "current_action": plan[0] if plan else "finish",
    }


async def researcher_node(state: WorkflowState | dict) -> dict:
    """Collect external context requested by the planner."""
    current_state = WorkflowState.model_validate(state)
    findings = await get_researcher().research_incident(
        event_type=current_state.event_type,
        payload=current_state.payload,
        plan=current_state.plan,
    )
    logger.info("Research findings created for incident %s", current_state.incident_id)
    return {
        "findings": findings,
        "status": "researched",
        "current_action": "finish",
    }


async def github_context_node(state: WorkflowState | dict) -> dict:
    """Collect repository and workflow context from GitHub."""
    current_state = WorkflowState.model_validate(state)
    findings = dict(current_state.findings)
    findings["github"] = await get_github_context().collect(current_state.payload)
    logger.info("GitHub context added for incident %s", current_state.incident_id)
    return {
        "findings": findings,
        "status": "context_collected",
        "current_action": "finish",
    }


async def fixer_node(state: WorkflowState | dict) -> dict:
    """Generate a human-readable fix proposal without changing code."""
    current_state = WorkflowState.model_validate(state)
    proposal = await get_fixer().propose_fix(
        event_type=current_state.event_type,
        payload=current_state.payload,
        plan=current_state.plan,
        findings=current_state.findings,
    )
    logger.info("Fix proposal created for incident %s", current_state.incident_id)
    return {
        "fix_proposal": proposal,
        "status": "fix_proposed",
        "current_action": "review_fix_proposal",
    }


async def validator_node(state: WorkflowState | dict) -> dict:
    """Create a read-only validation plan for the proposed fix."""
    current_state = WorkflowState.model_validate(state)
    findings = dict(current_state.findings)
    findings["validation"] = await get_validator().create_validation_plan(
        event_type=current_state.event_type,
        payload=current_state.payload,
        plan=current_state.plan,
        findings=current_state.findings,
        fix_proposal=current_state.fix_proposal,
    )
    logger.info("Validation plan created for incident %s", current_state.incident_id)
    return {
        "findings": findings,
        "validation_result": True,
        "status": "validated_plan",
        "current_action": "ready_for_human_review",
    }


async def notifier_node(state: WorkflowState | dict) -> dict:
    """Send final incident summary to configured notification channels."""
    current_state = WorkflowState.model_validate(state)
    findings = dict(current_state.findings)
    findings["notification"] = await get_notifier().notify(
        incident_id=current_state.incident_id,
        event_type=current_state.event_type,
        status=current_state.status,
        payload=current_state.payload,
        plan=current_state.plan,
        findings=current_state.findings,
        fix_proposal=current_state.fix_proposal,
    )
    logger.info("Notification step completed for incident %s", current_state.incident_id)
    return {
        "findings": findings,
        "status": "notification_sent" if findings["notification"].get("sent") else "notification_skipped",
        "current_action": "ready_for_human_review",
    }


def build_workflow():
    workflow = StateGraph(WorkflowState)
    workflow.add_node("planner", planner_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("github_context", github_context_node)
    workflow.add_node("fixer", fixer_node)
    workflow.add_node("validator", validator_node)
    workflow.add_node("notifier", notifier_node)
    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "researcher")
    workflow.add_edge("researcher", "github_context")
    workflow.add_edge("github_context", "fixer")
    workflow.add_edge("fixer", "validator")
    workflow.add_edge("validator", "notifier")
    workflow.add_edge("notifier", END)
    return workflow.compile()
