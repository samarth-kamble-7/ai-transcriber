# Checkpoint 01 — Build the Text Input and Preview

## First File to Open

- `app.py`

## Exact Commands

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
pytest tests/test_checkpoint_01.py
streamlit run app.py
```

## What to Explain on Camera

1. **Why start with text inputs before audio:** Both uploaded `.txt` files and pasted captions/notes flow into the exact same `editable_transcript` state—with zero API cost during UI iteration.
2. **Input validation at the boundary:** Explain how `validate_and_decode_txt` checks the `.txt` extension, empty files, the 1 MB size cap, and decodes using `utf-8-sig` so files exported with a UTF-8 BOM work seamlessly.
3. **Shared Streamlit session state:** Show how `load_transcript_into_editor` writes to `original_transcript` and `editable_transcript`, while `last_txt_signature` avoids overwriting manual edits during Streamlit reruns.

## Result to Show

1. Upload `samples/sample_transcript.txt` under **Upload transcript (.txt)** and show it populating the **Editable transcript** box and preview metrics.
2. Switch to **Paste transcript**, paste the same text, click **Load into Transcript Editor**, and confirm the exact same editor output and preview appear.
3. Show a specific validation error by clicking **Load into Transcript Editor** with blank input (or uploading a non-`.txt` file).

## Suggested Commit Message

```text
feat: add checkpoint 01 text upload, paste input, and shared transcript editor
```
