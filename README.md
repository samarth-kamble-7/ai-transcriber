# AI Transcriber & Document Studio

A local Python + Streamlit app that turns raw transcripts and notes into clean, downloadable documents (`.md` and `.docx`).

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
3. Copy the environment template and add your Gemini API key:
   ```bash
   cp .env.example .env
   ```
   Set `GEMINI_API_KEY` inside `.env`. Optional model override:
   - `GEMINI_FORMAT_MODEL` (default: `gemini-3.5-flash-lite`)
4. Launch the Streamlit app:
   ```bash
   streamlit run app.py
   ```

## Supported Formats & Limits

| Input / Export | Format | Limit / Notes |
| --- | --- | --- |
| Transcript upload | `.txt` (UTF-8, including UTF-8 BOM) | Max **1 MB**; goes straight to the editor with no API call |
| Paste transcript | Plain text | Max **100,000 characters**; goes straight to the editor with no API call |
| Document exports | Markdown (`.md`), Word (`.docx`) | Generated from one validated `FormattedDocument` structure; safe Unicode filenames derived from title |

## Document Styles

- **Clean Transcript:** Fixes punctuation, paragraph breaks, and readability while preserving what was said, speaker labels, timestamps, technical terms, and `[unclear]` markers.
- **Tutorial Notes:** Produces a title, short overview, topic headings, explanations, key takeaways, and verbatim commands/code snippets when present in the input.

## Sample Inputs

- [samples/sample_transcript.txt](samples/sample_transcript.txt) — A raw coding tutorial excerpt from a CSV Data Analyst demo containing speaker cues, timestamps, technical terms (`Streamlit`, `Pandas`, `unit_price`), commands, code, and an `[inaudible]` marker. Use it to test `.txt` upload, paste input, and both document styles.

## Running Tests

```bash
pytest -v
```

## Tutorial Checkpoints

- [Checkpoint 01 — Text input and preview](docs/tutorial/checkpoint_01.md)
- [Checkpoint 02 — Format a transcript and export it](docs/tutorial/checkpoint_02.md)
- [Checkpoint 04 — Rehearse the complete tutorial](docs/tutorial/checkpoint_04.md)
