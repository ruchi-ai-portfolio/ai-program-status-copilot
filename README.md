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

## Version 2

The user uploads:

- A Jira CSV export.
- A meeting notes `.txt` file.

The app uses the OpenAI API to generate:

- Executive summary.
- Top 5 risks.
- Top blockers.
- Recommended next actions.

## Configuration

Set an OpenAI API key before launching the app.

Environment variable:

```bash
export OPENAI_API_KEY="sk-your-api-key"
```

Or Streamlit secrets:

```bash
mkdir -p .streamlit
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Then edit `.streamlit/secrets.toml` with your real API key. Do not commit real
keys.

Optional model override:

```bash
export OPENAI_MODEL="gpt-4o-mini"
```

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

This is the initial working AI-powered version. The OpenAI call uses structured
JSON output so Streamlit can render each report section consistently.
