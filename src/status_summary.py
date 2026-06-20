"""AI-powered program status analysis for Jira exports and meeting notes."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

from src.config import DEFAULT_OPENAI_MODEL, get_openai_api_key


REPORT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "executive_summary": {
            "type": "string",
            "description": "A concise executive-ready status summary.",
        },
        "top_risks": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 5,
            "description": "The top five risks, ranked by impact and urgency.",
        },
        "top_blockers": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 5,
            "description": "Current blockers or impediments preventing progress.",
        },
        "recommended_next_actions": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 5,
            "description": "Specific recommended next actions with owners when known.",
        },
    },
    "required": [
        "executive_summary",
        "top_risks",
        "top_blockers",
        "recommended_next_actions",
    ],
}


SYSTEM_PROMPT = """You are an AI program status copilot for senior program leaders.
Analyze Jira tickets and meeting notes. Produce concise, evidence-based status
output suitable for an executive audience. Do not invent owners, dates, or facts.
When evidence is weak, say what needs confirmation."""


@dataclass(frozen=True)
class JiraIssue:
    """Normalized Jira issue fields sent to the OpenAI analysis prompt."""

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


class OpenAIConfigurationError(RuntimeError):
    """Raised when OpenAI configuration is missing or invalid."""


class OpenAIAnalysisError(RuntimeError):
    """Raised when the OpenAI analysis response cannot be used."""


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


def generate_status_report(
    jira_csv_text: str,
    meeting_notes_text: str,
    *,
    api_key: str | None = None,
    model: str = DEFAULT_OPENAI_MODEL,
    client: Any | None = None,
) -> ProgramStatusReport:
    """Generate an AI-powered program status report from Jira CSV and notes."""
    openai_client = client or _build_openai_client(api_key)
    prompt = _build_analysis_prompt(parse_jira_csv(jira_csv_text), meeting_notes_text)

    try:
        response = openai_client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "program_status_report",
                    "strict": True,
                    "schema": REPORT_SCHEMA,
                }
            },
        )
    except Exception as exc:
        raise OpenAIAnalysisError(f"OpenAI analysis failed: {exc}") from exc

    return _parse_report_response(response)


def _build_openai_client(api_key: str | None = None) -> OpenAI:
    resolved_api_key = (api_key or get_openai_api_key()).strip()
    if not resolved_api_key:
        raise OpenAIConfigurationError(
            "Set OPENAI_API_KEY or add it to Streamlit secrets before generating a report."
        )

    return OpenAI(api_key=resolved_api_key)


def _build_analysis_prompt(issues: list[JiraIssue], meeting_notes_text: str) -> str:
    issue_lines = "\n".join(_format_issue_for_prompt(issue) for issue in issues)
    if not issue_lines:
        issue_lines = "No Jira issues were provided."

    notes = meeting_notes_text.strip() or "No meeting notes were provided."

    return f"""Analyze the following program inputs.

Required output:
- Summarize the Jira tickets and meeting notes.
- Extract the top risks.
- Identify the top blockers.
- Generate an executive summary.
- Recommend specific next actions.

Jira tickets:
{issue_lines}

Meeting notes:
{notes}
"""


def _parse_report_response(response: Any) -> ProgramStatusReport:
    raw_text = getattr(response, "output_text", "")
    if not raw_text:
        raw_text = _extract_output_text(response)

    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise OpenAIAnalysisError("OpenAI returned a response that was not valid JSON.") from exc

    try:
        return ProgramStatusReport(
            executive_summary=str(payload["executive_summary"]).strip(),
            top_risks=_clean_items(payload["top_risks"])[:5],
            top_blockers=_clean_items(payload["top_blockers"])[:5],
            recommended_next_actions=_clean_items(payload["recommended_next_actions"])[:5],
        )
    except (KeyError, TypeError) as exc:
        raise OpenAIAnalysisError("OpenAI returned an incomplete program status report.") from exc


def _extract_output_text(response: Any) -> str:
    """Read text from SDK response shapes that do not expose output_text."""
    chunks: list[str] = []
    for output in getattr(response, "output", []) or []:
        for content in getattr(output, "content", []) or []:
            text = getattr(content, "text", "")
            if text:
                chunks.append(text)
    return "".join(chunks)


def _clean_items(value: Any) -> list[str]:
    if not isinstance(value, list):
        raise TypeError("Expected a list of report items.")

    items = [str(item).strip() for item in value if str(item).strip()]
    return items or ["No items identified."]


def _format_issue_for_prompt(issue: JiraIssue) -> str:
    return (
        f"- {issue.key or 'Unkeyed issue'} | {issue.summary or 'No summary'} | "
        f"Status: {issue.status or 'Unknown'} | Priority: {issue.priority or 'Unknown'} | "
        f"Assignee: {issue.assignee or 'Unassigned'} | Due: {issue.due_date or 'No due date'}"
    )


def _normalize_header(header: str) -> str:
    return "".join(character for character in header.lower() if character.isalnum())


def _first_value(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        value = row.get(key, "")
        if value:
            return value
    return ""
