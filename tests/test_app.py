from pathlib import Path

import app


class UploadedSample:
    """Small stand-in for Streamlit's uploaded file object."""

    def __init__(self, path: str) -> None:
        self.path = path

    def getvalue(self) -> bytes:
        return Path(self.path).read_bytes()


class Column:
    """Context manager stand-in for Streamlit columns."""

    def __enter__(self) -> "Column":
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_app_generates_report_from_uploaded_sample_files(monkeypatch) -> None:
    rendered_text: list[str] = []
    uploads = [
        UploadedSample("jira_sample.csv"),
        UploadedSample("meeting_notes_sample.txt"),
    ]
    report = app.ProgramStatusReport(
        executive_summary="AI-generated executive summary.",
        top_risks=["AI-generated risk."],
        top_blockers=["AI-generated blocker."],
        recommended_next_actions=["AI-generated next action."],
    )

    monkeypatch.setattr(app.st, "set_page_config", lambda **kwargs: None)
    monkeypatch.setattr(app.st, "title", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app.st, "write", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app.st, "subheader", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app.st, "markdown", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app.st, "info", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app.st, "error", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app.st, "spinner", lambda value: Column())
    monkeypatch.setattr(app.st, "columns", lambda count: [Column() for _ in range(count)])
    monkeypatch.setattr(app.st, "button", lambda label, disabled=False: True)
    monkeypatch.setattr(app.st, "file_uploader", lambda *args, **kwargs: uploads.pop(0))
    monkeypatch.setattr(app.st.sidebar, "text_input", lambda *args, **kwargs: "gpt-test")
    monkeypatch.setattr(app.st.sidebar, "success", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app.st.sidebar, "warning", lambda value: rendered_text.append(value))
    monkeypatch.setattr(app, "_resolve_openai_api_key", lambda: "test-key")
    monkeypatch.setattr(app, "generate_status_report", lambda *args, **kwargs: report)

    app.main()

    output = "\n".join(rendered_text)
    assert "Executive Summary" in output
    assert "Top 5 Risks" in output
    assert "Top Blockers" in output
    assert "Recommended Next Actions" in output
    assert "AI-generated executive summary." in output
