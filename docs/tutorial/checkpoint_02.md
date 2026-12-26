# Checkpoint 02 — Format a Transcript and Export It

## First File to Open

- `document_builder.py` (then `exporters.py` and `app.py`)

## Exact Commands

```bash
source .venv/bin/activate
cp .env.example .env
# Add your real GEMINI_API_KEY to .env before running live formatting
pytest tests/test_checkpoint_02.py
streamlit run app.py
```

## What to Explain on Camera

1. **One validated schema for every export:** Show `FormattedDocument` in `document_builder.py` and explain how Gemini Structured Outputs (`response_schema=FormattedDocument`) returns validated sections, paragraphs, bullet points, and code blocks instead of fragile free-form text.
2. **Two styles from one source:** Contrast **Clean Transcript** (preserving speaker labels, timestamps, and `[unclear]` markers) with **Tutorial Notes** (overview, topic headings, code blocks, and key takeaways).
3. **Preview and export parity:** Walk through `exporters.py` to show how `render_markdown` drives both the Streamlit preview and `.md` download, while `render_docx` uses real Word `Heading 1`, `Heading 2`, and `List Bullet` styles and derives a safe Unicode filename.
4. **Session state & staleness protection:** Show how `Generate Document` runs only on explicit click, caches the result across reruns, and asks the user to regenerate if they edit the transcript or switch styles.

## Result to Show

1. Load `samples/sample_transcript.txt`, choose **Tutorial Notes**, and click **Generate Document**.
2. Inspect the **Document Preview** alongside the **Original Transcript**, then click **Download Word (.docx)** and open the file in Microsoft Word / Pages / LibreOffice to confirm real heading styles, bullet lists, and code block formatting.
3. Switch to **Clean Transcript** (observe the stale-document warning), regenerate, and download the `.md` file to confirm it matches the preview.

## Suggested Commit Message

```text
feat: add checkpoint 02 gemini document formatting, preview, and md/docx exports
```
