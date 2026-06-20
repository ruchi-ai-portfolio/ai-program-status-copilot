"""Program status analysis for Jira exports and meeting notes.

Version 1 uses deterministic heuristics so the app can produce useful output
without requiring an AI provider or API key. This module is the right place to
add LLM prompt orchestration later.
"""

from __future__ import annotations

import csv
import io
from collections import Counter
from dataclasses import dataclass


RISK_WORDS = (
    "risk",
    "delay",
    "delayed",
    "blocked",
    "blocker",
    "dependency",
    "issue",
    "concern",
    "escalate",
    "slip",
)
BLOCKER_WORDS = ("blocker", "blocked", "waiting", "dependency", "approval", "escalation")
ACTION_WORDS = ("action", "next step", "follow up", "owner", "by ", "due")
HIGH_PRIORITIES = {"highest", "high", "critical", "p0", "p1"}
BLOCKED_STATUSES = {"blocked", "impediment", "on hold"}
DONE_STATUSES = {"done", "closed", "resolved", "complete", "completed"}


@dataclass(frozen=True)
class JiraIssue:
    """Normalized Jira issue fields used by the V1 analyzer."""

    key: str
    summary: str
    status: str
    priority: str
    assignee: str
    due_date: str


@dataclass(frozen=True)
class ProgramStatusReport:
    """Structured output displayed by the Streamlit app."""

    executive_summary: str
    top_risks: list[str]
    top_blockers: list[str]
    recommended_next_actions: list[str]


def parse_jira_csv(csv_text: str) -> list[JiraIssue]:
    """Parse a Jira CSV export into normalized issue records."""
    if not csv_text.strip():
        return []

    reader = csv.DictReader(io.StringIO(csv_text))
    issues: list[JiraIssue] = []

    for row in reader:
        normalized = {_normalize_header(key): value.strip() for key, value in row.items() if key}
        issues.append(
            JiraIssue(
                key=_first_value(normalized, "issuekey", "key", "id"),
                summary=_first_value(normalized, "summary", "title", "issue"),
                status=_first_value(normalized, "status", "state"),
                priority=_first_value(normalized, "priority", "severity"),
                assignee=_first_value(normalized, "assignee", "owner"),
                due_date=_first_value(normalized, "duedate", "due", "targetdate"),
            )
        )

    return issues


def generate_status_report(jira_csv_text: str, meeting_notes_text: str) -> ProgramStatusReport:
    """Generate a V1 program status report from Jira CSV and meeting notes."""
    issues = parse_jira_csv(jira_csv_text)
    note_lines = _meaningful_lines(meeting_notes_text)

    executive_summary = _build_executive_summary(issues, note_lines)
    top_risks = _top_risks(issues, note_lines)
    top_blockers = _top_blockers(issues, note_lines)
    recommended_next_actions = _recommended_actions(issues, note_lines)

    return ProgramStatusReport(
        executive_summary=executive_summary,
        top_risks=_fallback(top_risks, "No major risks detected in the uploaded inputs."),
        top_blockers=_fallback(top_blockers, "No blockers detected in the uploaded inputs."),
        recommended_next_actions=_fallback(
            recommended_next_actions,
            "Review the uploaded inputs with program leads and confirm the next reporting cadence.",
        ),
    )


def _build_executive_summary(issues: list[JiraIssue], note_lines: list[str]) -> str:
    """Create a concise status narrative from issue counts and note signals."""
    if not issues and not note_lines:
        return "Upload a Jira CSV and meeting notes file to generate a program status report."

    status_counts = Counter(issue.status or "Unknown" for issue in issues)
    blocked_count = sum(1 for issue in issues if _is_blocked_issue(issue))
    high_priority_count = sum(1 for issue in issues if _is_high_priority(issue))
    total_issues = len(issues)
    open_issues = sum(1 for issue in issues if issue.status.lower() not in DONE_STATUSES)

    status_snapshot = ", ".join(
        f"{status}: {count}" for status, count in status_counts.most_common(4)
    )
    if not status_snapshot:
        status_snapshot = "no Jira status data provided"

    note_signal_count = len(_lines_matching(note_lines, RISK_WORDS))

    return (
        f"Program status is based on {total_issues} Jira issues and {len(note_lines)} meeting note lines. "
        f"There are {open_issues} open issues, including {blocked_count} blocked items and "
        f"{high_priority_count} high-priority items. Jira status mix: {status_snapshot}. "
        f"Meeting notes contain {note_signal_count} risk or dependency signals that should be reviewed."
    )


def _top_risks(issues: list[JiraIssue], note_lines: list[str]) -> list[str]:
    """Rank the most important risks from Jira and notes."""
    risks: list[str] = []

    for issue in issues:
        if _is_blocked_issue(issue) or _is_high_priority(issue):
            risks.append(_format_issue(issue, "Risk"))

    for line in _lines_matching(note_lines, RISK_WORDS):
        risks.append(f"Meeting note risk: {line}")

    return _dedupe(risks)[:5]


def _top_blockers(issues: list[JiraIssue], note_lines: list[str]) -> list[str]:
    """Extract blocker-oriented items from Jira statuses and meeting notes."""
    blockers: list[str] = []

    for issue in issues:
        if _is_blocked_issue(issue):
            blockers.append(_format_issue(issue, "Blocker"))

    for line in _lines_matching(note_lines, BLOCKER_WORDS):
        blockers.append(f"Meeting note blocker: {line}")

    return _dedupe(blockers)[:5]


def _recommended_actions(issues: list[JiraIssue], note_lines: list[str]) -> list[str]:
    """Generate practical next actions tied to the detected signals."""
    actions: list[str] = []
    blocked_issues = [issue for issue in issues if _is_blocked_issue(issue)]
    high_priority_issues = [issue for issue in issues if _is_high_priority(issue)]
    unassigned_issues = [issue for issue in issues if issue.summary and not issue.assignee]

    if blocked_issues:
        actions.append("Assign owners and escalation dates for each blocked Jira issue.")
    if high_priority_issues:
        actions.append("Review high-priority Jira items with the program sponsor this week.")
    if unassigned_issues:
        actions.append("Confirm owners for Jira issues that do not have an assignee.")

    for line in _lines_matching(note_lines, ACTION_WORDS):
        actions.append(f"Follow up from meeting notes: {line}")

    if note_lines and not actions:
        actions.append("Convert meeting note decisions into tracked Jira actions with owners and dates.")

    return _dedupe(actions)[:5]


def _normalize_header(header: str) -> str:
    return "".join(character for character in header.lower() if character.isalnum())


def _first_value(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        value = row.get(key, "")
        if value:
            return value
    return ""


def _meaningful_lines(text: str) -> list[str]:
    return [line.strip("-* \t") for line in text.splitlines() if line.strip("-* \t")]


def _lines_matching(lines: list[str], keywords: tuple[str, ...]) -> list[str]:
    return [line for line in lines if any(keyword in line.lower() for keyword in keywords)]


def _is_high_priority(issue: JiraIssue) -> bool:
    return issue.priority.lower() in HIGH_PRIORITIES


def _is_blocked_issue(issue: JiraIssue) -> bool:
    status = issue.status.lower()
    summary = issue.summary.lower()
    return status in BLOCKED_STATUSES or any(keyword in summary for keyword in BLOCKER_WORDS)


def _format_issue(issue: JiraIssue, label: str) -> str:
    key = issue.key or "Unkeyed issue"
    summary = issue.summary or "No summary provided"
    status = issue.status or "Unknown status"
    priority = issue.priority or "No priority"
    assignee = issue.assignee or "Unassigned"
    due_date = f", due {issue.due_date}" if issue.due_date else ""
    return f"{label}: {key} - {summary} ({status}, {priority}, {assignee}{due_date})"


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    deduped: list[str] = []
    for item in items:
        if item not in seen:
            deduped.append(item)
            seen.add(item)
    return deduped


def _fallback(items: list[str], message: str) -> list[str]:
    return items if items else [message]
