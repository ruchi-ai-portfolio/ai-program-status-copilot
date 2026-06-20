"""Streamlit entry point for the AI Program Status Copilot."""

import streamlit as st

from src.status_summary import generate_status_report


def main() -> None:
    """Render the Version 1 Streamlit app."""
    st.set_page_config(
        page_title="AI Program Status Copilot",
        page_icon=":bar_chart:",
        layout="wide",
    )

    st.title("AI Program Status Copilot")
    st.write(
        "Upload a Jira CSV and meeting notes file to generate a concise program "
        "status report."
    )

    jira_file = st.file_uploader(
        "Jira CSV",
        type=["csv"],
        help="Upload a Jira issue export with fields such as key, summary, status, priority, assignee, and due date.",
    )
    notes_file = st.file_uploader(
        "Meeting notes text file",
        type=["txt"],
        help="Upload meeting notes that mention risks, blockers, decisions, or next actions.",
    )

    can_generate = jira_file is not None and notes_file is not None
    if not can_generate:
        st.info("Upload both files to generate the Version 1 status report.")

    if st.button("Generate Status Report", disabled=not can_generate):
        jira_csv_text = jira_file.getvalue().decode("utf-8-sig")
        meeting_notes_text = notes_file.getvalue().decode("utf-8-sig")
        report = generate_status_report(jira_csv_text, meeting_notes_text)

        st.subheader("Executive Summary")
        st.write(report.executive_summary)

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Top 5 Risks")
            _render_list(report.top_risks)

            st.subheader("Top Blockers")
            _render_list(report.top_blockers)

        with col2:
            st.subheader("Recommended Next Actions")
            _render_list(report.recommended_next_actions)


def _render_list(items: list[str]) -> None:
    """Render report items consistently in Streamlit."""
    for item in items:
        st.write(f"- {item}")


if __name__ == "__main__":
    main()
