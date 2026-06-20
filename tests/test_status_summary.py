import json

import pytest

from src.status_summary import (
    OpenAIConfigurationError,
    generate_status_report,
    parse_jira_csv,
)


class FakeResponse:
    def __init__(self, payload: dict[str, object]) -> None:
        self.output_text = json.dumps(payload)


class FakeResponses:
    def __init__(self) -> None:
        self.last_request: dict[str, object] | None = None

    def create(self, **kwargs):
        self.last_request = kwargs
        return FakeResponse(
            {
                "executive_summary": "AI-generated executive summary.",
                "top_risks": ["Delivery risk from blocked vendor integration."],
                "top_blockers": ["Vendor integration is blocked."],
                "recommended_next_actions": ["Escalate vendor credentials by Friday."],
            }
        )


class FakeClient:
    def __init__(self) -> None:
        self.responses = FakeResponses()


def test_parse_jira_csv_normalizes_common_fields() -> None:
    csv_text = """Issue Key,Summary,Status,Priority,Assignee,Due Date
AI-1,Vendor integration is blocked,Blocked,High,Ravi,2026-07-01
"""

    issues = parse_jira_csv(csv_text)

    assert len(issues) == 1
    assert issues[0].key == "AI-1"
    assert issues[0].status == "Blocked"
    assert issues[0].priority == "High"


def test_generate_status_report_uses_openai_structured_outputs() -> None:
    client = FakeClient()
    csv_text = """Issue Key,Summary,Status,Priority,Assignee,Due Date
AI-1,Vendor integration is blocked,Blocked,High,Ravi,2026-07-01
"""
    notes_text = "Risk: data migration may slip."

    report = generate_status_report(
        csv_text,
        notes_text,
        model="gpt-test",
        client=client,
    )

    request = client.responses.last_request
    assert request is not None
    assert request["model"] == "gpt-test"
    assert request["text"]["format"]["type"] == "json_schema"
    assert "AI-1" in request["input"][1]["content"]
    assert report.executive_summary == "AI-generated executive summary."
    assert report.top_risks
    assert report.top_blockers
    assert report.recommended_next_actions


def test_generate_status_report_requires_api_key_without_client(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(OpenAIConfigurationError):
        generate_status_report("Issue Key,Summary\nAI-1,Test", "notes")
