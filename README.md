# AI Program Status Copilot

A Streamlit prototype for an AI-assisted program status workflow.

The copilot will help program teams turn raw updates into concise executive
summaries, risks, decisions, and next actions.

## Project Structure

```text
.
├── app.py
├── requirements.txt
├── README.md
├── jira_sample.csv
├── meeting_notes_sample.txt
├── src/
│   ├── __init__.py
│   └── status_summary.py
└── tests/
    ├── __init__.py
    └── test_status_summary.py
```

## Components

- `app.py`: Streamlit entry point and upload-based user interface.
- `src/`: Application logic that will hold parsing, AI prompts, status models,
  and reusable workflow code.
- `tests/`: Automated tests for the application logic.
- `requirements.txt`: Python dependencies needed to run and test the project.
- `jira_sample.csv`: Sample Jira export for testing the app.
- `meeting_notes_sample.txt`: Sample meeting notes for testing the app.

## Version 1

The user uploads:

- A Jira CSV export.
- A meeting notes `.txt` file.

The app generates:

- Executive summary.
- Top 5 risks.
- Top blockers.
- Recommended next actions.

Version 1 uses deterministic keyword and status heuristics. A future version can
replace or enhance this logic with an LLM-backed workflow.

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Test

```bash
pytest
```

## Current Status

This is the initial scaffold. The AI summarization logic is represented by
deterministic Version 1 logic so the app can run while the AI workflow is being
designed.
