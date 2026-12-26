# Checkpoint 04 — Rehearse the Complete Tutorial

## First File to Open

- `app.py` (walk through the full flow from input -> editor -> `document_builder.py` -> `exporters.py`)

## Exact Commands

```bash
# 1. Rehearse a clean install in a fresh virtual environment
uv venv /tmp/ai-transcriber-clean-venv --python 3.12
uv pip install --python /tmp/ai-transcriber-clean-venv/bin/python -r requirements.txt
/tmp/ai-transcriber-clean-venv/bin/pytest -v
rm -rf /tmp/ai-transcriber-clean-venv

# 2. Launch the app from your project environment for the live rehearsal
source .venv/bin/activate
streamlit run app.py
```

## What to Explain on Camera

1. **Clean-workspace confidence:** Show that all dependencies install cleanly from `requirements.txt` and `pytest` passes with mocked Gemini responses before touching live quota.
2. **Both text workflows in one editor:** Demonstrate uploading `samples/sample_transcript.txt` (UTF-8 `.txt`) and pasting a transcript, showing both feed the exact same editable transcript state with zero API calls until **Generate Document** is clicked.
3. **Two structured outputs from one source:** Generate **Tutorial Notes**, inspect the Word `.docx` download with real heading/list styles, then switch to **Clean Transcript** (showing the stale-document regenerate guard) and download the `.md` export.
4. **Guardrails & privacy:** Highlight specific error messages (blank input, non-`.txt` file, missing `GEMINI_API_KEY`) and confirm `.env` stays ignored by Git.

## Result to Show

1. `pytest -v` passes all automated tests across Checkpoints 01, 02, and 04.
2. In Streamlit (`localhost:8501`), edit a technical term in `samples/sample_transcript.txt`, generate **Tutorial Notes**, and open the downloaded `.docx` file.
3. Paste an existing transcript, generate **Clean Transcript**, and open the downloaded `.md` file matching the preview.

## Suggested Commit Message

```text
test: add checkpoint 04 end-to-end rehearsal checks and tutorial guide
```
