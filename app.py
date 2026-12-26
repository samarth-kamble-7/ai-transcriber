"""AI Transcriber & Document Studio — Streamlit application."""

from __future__ import annotations

import hashlib
from pathlib import Path

import streamlit as st

MAX_TEXT_FILE_BYTES = 1 * 1024 * 1024  # 1 MB
MAX_TRANSCRIPT_CHARS = 100_000


def validate_transcript_text(text: str) -> str:
    """Validate and normalize transcript text before loading into the editor."""
    if not text or not text.strip():
        raise ValueError(
            "Transcript input is blank. Please upload a non-empty .txt file or paste transcript text."
        )

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if len(normalized) > MAX_TRANSCRIPT_CHARS:
        raise ValueError(
            f"Transcript text is too long ({len(normalized):,} characters). "
            f"Maximum supported length is {MAX_TRANSCRIPT_CHARS:,} characters."
        )
    return normalized


def validate_and_decode_txt(filename: str, raw_bytes: bytes) -> str:
    """Validate extension, size, and UTF-8 (with optional BOM) encoding for .txt uploads."""
    if Path(filename).suffix.lower() != ".txt":
        raise ValueError(
            f"Unsupported file type '{Path(filename).suffix or 'unknown'}'. "
            "Please upload a UTF-8 .txt transcript file."
        )

    if len(raw_bytes) == 0:
        raise ValueError("The uploaded .txt file is empty.")

    if len(raw_bytes) > MAX_TEXT_FILE_BYTES:
        size_mb = len(raw_bytes) / (1024 * 1024)
        max_mb = MAX_TEXT_FILE_BYTES / (1024 * 1024)
        raise ValueError(
            f"Uploaded .txt file is too large ({size_mb:.2f} MB). "
            f"Maximum supported .txt size is {max_mb:.0f} MB."
        )

    try:
        decoded = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(
            "Invalid text encoding. Please save and upload the file as UTF-8 "
            "(with or without BOM)."
        ) from exc

    return validate_transcript_text(decoded)


def init_session_state() -> None:
    """Initialize required Streamlit session state keys once."""
    defaults: dict[str, object] = {
        "input_mode": "Upload transcript (.txt)",
        "transcript_source": None,
        "transcript_source_label": "",
        "original_transcript": "",
        "editable_transcript": "",
        "paste_draft": "",
        "last_txt_signature": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def load_transcript_into_editor(text: str, source: str, source_label: str) -> None:
    """Store validated transcript text into the shared editor session state."""
    st.session_state["original_transcript"] = text
    st.session_state["editable_transcript"] = text
    st.session_state["transcript_source"] = source
    st.session_state["transcript_source_label"] = source_label


def _file_signature(filename: str, raw_bytes: bytes) -> tuple[str, int, str]:
    digest = hashlib.sha256(raw_bytes).hexdigest()
    return (filename, len(raw_bytes), digest)


def render_sidebar() -> None:
    """Render workspace limits and local-processing note in the sidebar."""
    with st.sidebar:
        st.header("Supported Inputs & Limits")
        st.markdown(
            f"""
- **Transcript upload:** UTF-8 `.txt` (including UTF-8 BOM), up to **{MAX_TEXT_FILE_BYTES // (1024 * 1024)} MB**
- **Paste / editor text:** Up to **{MAX_TRANSCRIPT_CHARS:,} characters**
            """.strip()
        )
        st.divider()
        st.caption("Text uploads and pasted transcripts stay local—no transcription API calls are made.")


def render_input_section() -> None:
    """Render the text input selector feeding the shared editable transcript."""
    st.subheader("1. Choose Input")
    mode = st.radio(
        "Input method",
        options=[
            "Upload transcript (.txt)",
            "Paste transcript",
        ],
        horizontal=True,
        key="input_mode",
        label_visibility="collapsed",
    )

    if mode == "Upload transcript (.txt)":
        uploaded_txt = st.file_uploader(
            "Upload a UTF-8 .txt transcript (max 1 MB; UTF-8 BOM supported)",
            accept_multiple_files=False,
            key="txt_uploader",
        )
        if uploaded_txt is None:
            st.session_state["last_txt_signature"] = None
        else:
            raw_bytes = uploaded_txt.getvalue()
            sig = _file_signature(uploaded_txt.name, raw_bytes)
            if st.session_state["last_txt_signature"] != sig:
                try:
                    decoded_text = validate_and_decode_txt(uploaded_txt.name, raw_bytes)
                except ValueError as err:
                    st.error(str(err))
                else:
                    st.session_state["last_txt_signature"] = sig
                    load_transcript_into_editor(
                        decoded_text,
                        source="upload_txt",
                        source_label=f"Uploaded file: {uploaded_txt.name}",
                    )
                    st.success(f"Loaded `{uploaded_txt.name}` into the transcript editor.")
            elif st.button("Reload original file into editor"):
                try:
                    decoded_text = validate_and_decode_txt(uploaded_txt.name, raw_bytes)
                except ValueError as err:
                    st.error(str(err))
                else:
                    load_transcript_into_editor(
                        decoded_text,
                        source="upload_txt",
                        source_label=f"Uploaded file: {uploaded_txt.name}",
                    )
                    st.info("Restored the uploaded transcript in the editor.")

    else:
        st.text_area(
            "Paste captions, rough notes, or an existing transcript",
            key="paste_draft",
            height=180,
            placeholder="Paste your raw transcript here, then click 'Load into Transcript Editor'...",
        )
        if st.button("Load into Transcript Editor", type="primary"):
            try:
                validated = validate_transcript_text(st.session_state["paste_draft"])
            except ValueError as err:
                st.error(str(err))
            else:
                load_transcript_into_editor(
                    validated,
                    source="paste",
                    source_label="Pasted transcript",
                )
                st.success("Loaded pasted text into the transcript editor.")


def render_editor_and_preview() -> None:
    """Render the shared editable transcript and live text preview."""
    st.subheader("2. Review & Edit Transcript")

    source_label = st.session_state.get("transcript_source_label")
    if source_label:
        st.caption(f"Active source: **{source_label}**")
    else:
        st.caption("No transcript loaded yet. Upload a `.txt` file or paste text above.")

    st.text_area(
        "Editable transcript",
        key="editable_transcript",
        height=260,
        placeholder="Loaded transcript text will appear here for review and editing...",
    )

    current_text = st.session_state["editable_transcript"]
    if not current_text.strip():
        return

    char_count = len(current_text)
    word_count = len(current_text.split())
    line_count = len(current_text.splitlines())

    col1, col2, col3 = st.columns(3)
    col1.metric("Characters", f"{char_count:,}")
    col2.metric("Words", f"{word_count:,}")
    col3.metric("Lines", f"{line_count:,}")

    with st.expander("Preview & Original Source Comparison", expanded=True):
        tab_preview, tab_original = st.tabs(["Current Editor Preview", "Original Loaded Transcript"])
        with tab_preview:
            st.text(current_text)
        with tab_original:
            st.text(st.session_state["original_transcript"])


def main() -> None:
    """Run the Streamlit UI."""
    st.set_page_config(
        page_title="AI Transcriber & Document Studio",
        page_icon="🎙️",
        layout="wide",
    )
    init_session_state()

    st.title("AI Transcriber & Document Studio")
    st.caption("Turn recordings and raw transcripts into clean, downloadable documents.")

    render_sidebar()
    render_input_section()
    st.divider()
    render_editor_and_preview()


if __name__ == "__main__":
    main()
