# AI Transcriber & Document Studio

A local Python + Streamlit app that turns recordings and raw transcripts into clean, downloadable documents (`.md`, `.docx`, and `.srt` captions for timed recordings).

## Setup (macOS / Apple Silicon)

1. Create and activate a virtual environment (Python 3.12 recommended):
   ```bash
   uv venv .venv --python 3.12
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   uv pip install -r requirements.txt
   ```
3. Copy the environment template (required starting in Checkpoint 02/03 for OpenAI API calls; Checkpoint 01 runs completely locally with no API key):
   ```bash
   cp .env.example .env
   ```
4. Launch the Streamlit app:
   ```bash
   streamlit run app.py
   ```

## Supported Formats & Limits

| Input / Export | Format | Limit / Notes |
| --- | --- | --- |
| Transcript upload | `.txt` (UTF-8, including UTF-8 BOM) | Max **1 MB**; goes straight to the editor with no API call |
| Paste transcript | Plain text | Max **100,000 characters**; goes straight to the editor with no API call |
| Audio recording *(Checkpoint 03)* | `.wav`, `.mp3` (plus `.mp4` after verification) | Max **25 MB** (OpenAI Audio API limit); short 30–60s clips recommended for demos |

## Sample Inputs

- [samples/sample_transcript.txt](samples/sample_transcript.txt) — A raw coding tutorial excerpt from a CSV Data Analyst demo containing speaker cues, timestamps, technical terms (`Streamlit`, `Pandas`, `unit_price`), commands, code, and an `[inaudible]` marker. Use it to test both `.txt` upload and paste input.

## Running Tests

```bash
pytest
```

## Tutorial Checkpoints

- [Checkpoint 01 — Text input and preview](docs/tutorial/checkpoint_01.md)
