import json
import os
from typing import Any

import requests
import streamlit as st


BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")

DEMO_PAYLOAD = {
    "repository": "langchain-ai/langgraph",
    "workflow": "CI",
    "branch": "main",
    "summary": "The CI pipeline failed after a dependency install step timed out.",
}


st.set_page_config(
    page_title="Sentinal OpsCenter",
    page_icon="S",
    layout="wide",
)


st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    .metric-card {
        border: 1px solid #d8dee8;
        border-radius: 8px;
        padding: 0.9rem 1rem;
        background: #ffffff;
    }
    .metric-label {
        color: #5f6b7a;
        font-size: 0.82rem;
        margin-bottom: 0.25rem;
    }
    .metric-value {
        color: #101828;
        font-size: 1.1rem;
        font-weight: 650;
    }
    .workflow-row {
        border: 1px solid #d8dee8;
        border-radius: 8px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.7rem;
        background: #ffffff;
    }
    .muted {
        color: #667085;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_json(path: str, timeout: int = 8) -> tuple[dict[str, Any] | list[Any] | None, str | None]:
    try:
        response = requests.get(f"{BACKEND_URL}{path}", timeout=timeout)
        response.raise_for_status()
        return response.json(), None
    except requests.RequestException as exc:
        return None, str(exc)


def post_json(path: str, payload: dict[str, Any], timeout: int = 10) -> tuple[dict[str, Any] | None, str | None]:
    try:
        response = requests.post(f"{BACKEND_URL}{path}", json=payload, timeout=timeout)
        response.raise_for_status()
        return response.json(), None
    except requests.RequestException as exc:
        return None, str(exc)


def status_tone(status: str) -> str:
    if status in {
        "planned",
        "researched",
        "context_collected",
        "fix_proposed",
        "validated_plan",
        "notification_sent",
    }:
        return "green"
    if status == "notification_skipped":
        return "orange"
    if status == "failed":
        return "red"
    if status == "started":
        return "orange"
    return "blue"


def render_metric(label: str, value: str) -> None:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def workflow_counts(workflows: list[dict[str, Any]]) -> dict[str, int]:
    counts = {
        "fix_proposed": 0,
        "validated_plan": 0,
        "notification_sent": 0,
        "notification_skipped": 0,
        "context_collected": 0,
        "researched": 0,
        "planned": 0,
        "started": 0,
        "failed": 0,
    }
    for workflow in workflows:
        status = workflow.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1
    return counts


def timeline_steps(workflow: dict[str, Any]) -> list[tuple[str, bool]]:
    status = workflow.get("status")
    findings = workflow.get("findings") or {}
    return [
        ("Webhook", True),
        ("Planner", bool(workflow.get("plan"))),
        ("Research", bool(findings.get("summary") or findings.get("sources"))),
        ("GitHub", bool(findings.get("github"))),
        ("Fix", bool(workflow.get("fix_proposal"))),
        ("Validation", bool(findings.get("validation"))),
        ("Notify", status in {"notification_sent", "notification_skipped"}),
    ]


def render_timeline(workflow: dict[str, Any]) -> None:
    steps = timeline_steps(workflow)
    labels = []
    for label, done in steps:
        marker = "[x]" if done else "[ ]"
        labels.append(f"{marker} {label}")
    st.caption(" -> ".join(labels))


@st.fragment(run_every="5s")
def render_workflows() -> None:
    workflows_data, workflows_error = get_json("/workflows?limit=10")
    if workflows_error:
        st.error(f"Could not fetch workflows: {workflows_error}")
        return

    workflows = workflows_data if isinstance(workflows_data, list) else []
    counts = workflow_counts(workflows)

    metric_cols = st.columns(4)
    with metric_cols[0]:
        render_metric("Recent workflows", str(len(workflows)))
    with metric_cols[1]:
        ready_count = counts.get("notification_sent", 0) + counts.get("notification_skipped", 0)
        render_metric("Ready review", str(ready_count))
    with metric_cols[2]:
        render_metric("Running", str(counts.get("started", 0)))
    with metric_cols[3]:
        render_metric("Failed", str(counts.get("failed", 0)))

    st.divider()

    if not workflows:
        st.info("No workflows yet. Trigger a test incident to start the planner.")
        return

    for workflow in workflows:
        status = workflow.get("status", "unknown")
        plan = workflow.get("plan") or []
        findings = workflow.get("findings") or {}
        fix_proposal = workflow.get("fix_proposal")
        current_step = workflow.get("current_step") or "none"
        created_at = workflow.get("created_at", "unknown")

        with st.container():
            st.markdown(
                f"""
                <div class="workflow-row">
                    <strong>{workflow.get("event_type", "unknown")}</strong>
                    <div class="muted">ID: {workflow.get("id", "unknown")}</div>
                    <div class="muted">Created: {created_at}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            cols = st.columns([1, 1, 2])
            cols[0].badge(status, color=status_tone(status))
            cols[1].caption(f"Current step: {current_step}")
            cols[2].caption(f"Plan steps: {len(plan)}")
            render_timeline(workflow)

            if plan:
                with st.expander("Planner output", expanded=status == "planned"):
                    for index, step in enumerate(plan, start=1):
                        st.write(f"{index}. `{step}`")

            if fix_proposal:
                with st.expander("Fix proposal", expanded=status in {"fix_proposed", "validated_plan"}):
                    st.markdown(fix_proposal)

            if findings:
                with st.expander(
                    "Research findings",
                    expanded=status in {"researched", "context_collected"},
                ):
                    if findings.get("skipped"):
                        st.warning(findings.get("reason") or findings.get("summary") or "Research skipped.")
                    else:
                        st.write(findings.get("summary") or "Research completed.")

                    if findings.get("query"):
                        st.caption(f"Query: {findings['query']}")

                    sources = findings.get("sources") or []
                    for source in sources:
                        title = source.get("title") or source.get("url") or "Untitled source"
                        url = source.get("url")
                        content = source.get("content")
                        if url:
                            st.markdown(f"- [{title}]({url})")
                        else:
                            st.markdown(f"- {title}")
                        if content:
                            st.caption(content[:260])

                github = findings.get("github") or {}
                if github:
                    with st.expander("GitHub context", expanded=status == "context_collected"):
                        if not github.get("available"):
                            st.warning(github.get("reason") or "GitHub context unavailable.")
                        else:
                            repo = github.get("repo") or {}
                            repo_name = repo.get("full_name") or github.get("repository")
                            repo_url = repo.get("html_url")
                            if repo_url:
                                st.markdown(f"Repository: [{repo_name}]({repo_url})")
                            else:
                                st.write(f"Repository: {repo_name}")
                            st.caption(f"Branch: {github.get('branch') or repo.get('default_branch') or 'unknown'}")

                            recent_runs = github.get("recent_runs") or []
                            if recent_runs:
                                st.markdown("Recent workflow runs")
                                for run in recent_runs:
                                    label = f"{run.get('name') or 'workflow'} - {run.get('conclusion') or run.get('status')}"
                                    if run.get("html_url"):
                                        st.markdown(f"- [{label}]({run['html_url']})")
                                    else:
                                        st.markdown(f"- {label}")

                validation = findings.get("validation") or {}
                if validation:
                    with st.expander("Validation plan", expanded=status == "validated_plan"):
                        st.write(validation.get("summary") or "Validation plan ready.")
                        st.caption(f"Confidence: {validation.get('confidence', 'medium')}")

                        commands = validation.get("commands") or []
                        if commands:
                            st.markdown("Commands/checks")
                            for command in commands:
                                st.code(str(command), language="powershell")

                        signals = validation.get("expected_signals") or []
                        if signals:
                            st.markdown("Expected success signals")
                            for signal in signals:
                                st.markdown(f"- {signal}")

                        if validation.get("rollback_notes"):
                            st.markdown("Rollback notes")
                            st.write(validation["rollback_notes"])

                notification = findings.get("notification") or {}
                if notification:
                    with st.expander(
                        "Notification",
                        expanded=status in {"notification_sent", "notification_skipped"},
                    ):
                        if notification.get("sent"):
                            st.success(notification.get("message") or "Discord notification sent.")
                        else:
                            st.warning(notification.get("reason") or "Notification skipped.")

                            recent_commits = github.get("recent_commits") or []
                            if recent_commits:
                                st.markdown("Recent commits")
                                for commit in recent_commits:
                                    label = f"{commit.get('sha')} {commit.get('message')}"
                                    if commit.get("html_url"):
                                        st.markdown(f"- [{label}]({commit['html_url']})")
                                    else:
                                        st.markdown(f"- {label}")

                            open_issues = github.get("open_issues") or []
                            if open_issues:
                                st.markdown("Open issues")
                                for issue in open_issues:
                                    label = f"#{issue.get('number')} {issue.get('title')}"
                                    if issue.get("html_url"):
                                        st.markdown(f"- [{label}]({issue['html_url']})")
                                    else:
                                        st.markdown(f"- {label}")

            if workflow.get("error"):
                with st.expander("Error details", expanded=True):
                    st.code(workflow["error"])


st.title("Sentinal OpsCenter")
st.caption("Planner, research, GitHub context, fix proposal, validation, and notification workflow")

health_data, health_error = get_json("/health")
if health_error:
    st.error(f"Backend offline at {BACKEND_URL}: {health_error}")
else:
    st.success(f"Backend online: {health_data.get('service', 'sentinal OpsCenter')} at {BACKEND_URL}")

left, right = st.columns([0.85, 1.15], gap="large")

with left:
    st.subheader("Trigger Incident")
    event_type = st.text_input("Event type", "github.workflow_run.failed")
    payload_text = st.text_area(
        "Payload JSON",
        value=json.dumps(DEMO_PAYLOAD, indent=2),
        height=220,
    )

    col_a, col_b = st.columns(2)
    trigger_demo = col_a.button("Trigger Test Incident", type="primary", use_container_width=True)
    validate_payload = col_b.button("Validate Payload", use_container_width=True)

    if trigger_demo or validate_payload:
        try:
            payload_data = json.loads(payload_text)
            if not isinstance(payload_data, dict):
                raise ValueError("Payload must be a JSON object.")

            if validate_payload and not trigger_demo:
                st.success("Payload is valid JSON.")

            if trigger_demo:
                response_data, response_error = post_json(
                    "/webhook",
                    {"event": event_type, "data": payload_data},
                )
                if response_error:
                    st.error(f"Webhook failed: {response_error}")
                else:
                    st.success(f"Webhook accepted: {response_data}")
        except (json.JSONDecodeError, ValueError) as exc:
            st.error(f"Invalid payload: {exc}")

with right:
    st.subheader("Workflow Monitor")
    st.caption("Auto-refreshes every 5 seconds while this page is open.")
    render_workflows()
