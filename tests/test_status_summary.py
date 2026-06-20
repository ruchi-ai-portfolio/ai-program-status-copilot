from src.status_summary import generate_status_report, parse_jira_csv


def test_parse_jira_csv_normalizes_common_fields() -> None:
    csv_text = """Issue Key,Summary,Status,Priority,Assignee,Due Date
AI-1,Vendor integration is blocked,Blocked,High,Ravi,2026-07-01
"""

    issues = parse_jira_csv(csv_text)

    assert len(issues) == 1
    assert issues[0].key == "AI-1"
    assert issues[0].status == "Blocked"
    assert issues[0].priority == "High"


def test_generate_status_report_returns_risks_blockers_and_actions() -> None:
    csv_text = """Issue Key,Summary,Status,Priority,Assignee,Due Date
AI-1,Vendor integration is blocked,Blocked,High,Ravi,2026-07-01
AI-2,Finalize launch checklist,In Progress,Medium,Avery,2026-07-08
"""
    notes_text = """
- Risk: data migration may slip because validation is behind.
- Blocker: security approval is waiting on the vendor.
- Action: Avery to confirm launch readiness by Friday.
"""

    report = generate_status_report(csv_text, notes_text)

    assert "2 Jira issues" in report.executive_summary
    assert len(report.top_risks) >= 2
    assert any("AI-1" in blocker for blocker in report.top_blockers)
    assert any("Avery" in action for action in report.recommended_next_actions)
