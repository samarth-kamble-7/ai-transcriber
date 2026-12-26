"""Checkpoint 01 tests for text input validation and shared editor state."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app import (
    MAX_TEXT_FILE_BYTES,
    MAX_TRANSCRIPT_CHARS,
    validate_and_decode_txt,
    validate_transcript_text,
)

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
SAMPLE_PATH = Path(__file__).resolve().parent.parent / "samples" / "sample_transcript.txt"


def test_same_transcript_works_through_txt_upload_and_paste() -> None:
    """UTF-8 .txt (with/without BOM) and paste normalization yield identical editor text."""
    sample_text = SAMPLE_PATH.read_text(encoding="utf-8")

    from_utf8 = validate_and_decode_txt("sample_transcript.txt", sample_text.encode("utf-8"))
    from_bom = validate_and_decode_txt("sample_transcript.txt", sample_text.encode("utf-8-sig"))
    from_paste = validate_transcript_text(sample_text)

    assert from_utf8 == from_bom == from_paste


def test_rejects_blank_input() -> None:
    with pytest.raises(ValueError, match="blank"):
        validate_transcript_text("   \n\t  ")

    with pytest.raises(ValueError, match="empty"):
        validate_and_decode_txt("empty.txt", b"")


def test_rejects_unsupported_file_extension() -> None:
    with pytest.raises(ValueError, match="Unsupported file type"):
        validate_and_decode_txt("notes.pdf", b"hello")


def test_rejects_invalid_utf8_encoding() -> None:
    with pytest.raises(ValueError, match="Invalid text encoding"):
        validate_and_decode_txt("bad.txt", b"\xff\xfe\x00\x00invalid")


def test_rejects_oversized_txt_and_text() -> None:
    oversized_bytes = b"a" * (MAX_TEXT_FILE_BYTES + 1)
    with pytest.raises(ValueError, match="too large"):
        validate_and_decode_txt("huge.txt", oversized_bytes)

    oversized_text = "a" * (MAX_TRANSCRIPT_CHARS + 1)
    with pytest.raises(ValueError, match="too long"):
        validate_transcript_text(oversized_text)


def test_streamlit_paste_flow_updates_shared_editor_and_preview() -> None:
    """AppTest verifies paste flow populates editable_transcript and handles blank errors."""
    sample_text = SAMPLE_PATH.read_text(encoding="utf-8")
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()

    # Switch to Paste transcript
    at.radio[0].set_value("Paste transcript").run()

    # Blank paste triggers error message
    at.button[0].click().run()
    assert len(at.error) == 1
    assert "blank" in at.error[0].value.lower()

    # Pasting valid sample transcript loads into editable_transcript
    at.text_area[0].set_value(sample_text).run()
    at.button[0].click().run()

    assert len(at.error) == 0
    assert at.session_state["editable_transcript"] == validate_transcript_text(sample_text)
    assert at.session_state["original_transcript"] == validate_transcript_text(sample_text)
    assert at.session_state["transcript_source"] == "paste"
