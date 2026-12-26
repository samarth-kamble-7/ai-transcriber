"""AI Transcriber & Document Studio — Streamlit application."""

from __future__ import annotations

import hashlib
from pathlib import Path

import streamlit as st

from document_builder import (
    DocumentBuilderError,
    DocumentStyle,
    FormattedDocument,
    FormattingProvider,
    format_transcript,
    get_format_model_name,
)
from exporters import render_docx, render_markdown, safe_filename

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
        "document_style": DocumentStyle.CLEAN_TRANSCRIPT.value,
        "generated_document": None,
        "generated_markdown": "",
        "generated_docx_bytes": b"",
        "generated_snapshot": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def clear_generated_document() -> None:
    """Clear previously generated document state when a new input is loaded."""
    st.session_state["generated_document"] = None
    st.session_state["generated_markdown"] = ""
    st.session_state["generated_docx_bytes"] = b""
    st.session_state["generated_snapshot"] = None


def load_transcript_into_editor(text: str, source: str, source_label: str) -> None:
    """Store validated transcript text into the shared editor and clear stale outputs."""
    st.session_state["original_transcript"] = text
    st.session_state["editable_transcript"] = text
    st.session_state["transcript_source"] = source
    st.session_state["transcript_source_label"] = source_label
    clear_generated_document()


def generate_document_into_state(
    transcript: str,
    style: DocumentStyle,
    model: str | None = None,
    provider: FormattingProvider | None = None,
) -> FormattedDocument:
    """Generate a validated document and cache its preview and export payloads in session state."""
    validated_transcript = validate_transcript_text(transcript)
    doc = format_transcript(
        transcript=validated_transcript,
        style=style,
        model=model,
        provider=provider,
    )
    markdown_text = render_markdown(doc)
    docx_bytes = render_docx(doc)

    st.session_state["generated_document"] = doc
    st.session_state["generated_markdown"] = markdown_text
    st.session_state["generated_docx_bytes"] = docx_bytes
    st.session_state["generated_snapshot"] = (transcript, style.value)
    return doc


def _file_signature(filename: str, raw_bytes: bytes) -> tuple[str, int, str]:
    digest = hashlib.sha256(raw_bytes).hexdigest()
    return (filename, len(raw_bytes), digest)


def _load_uploaded_txt(filename: str, raw_bytes: bytes, sig: tuple[str, int, str]) -> bool:
    """Validate and load an uploaded .txt file into editor state."""
    try:
        decoded_text = validate_and_decode_txt(filename, raw_bytes)
    except ValueError as err:
        st.error(str(err))
        return False

    st.session_state["last_txt_signature"] = sig
    load_transcript_into_editor(
        decoded_text,
        source="upload_txt",
        source_label=f"Uploaded file: {filename}",
    )
    return True


def render_sidebar() -> None:
    """Render workspace limits and formatting model details in the sidebar."""
    with st.sidebar:
        st.header("Supported Inputs & Limits")
        st.markdown(
            f"""
- **Transcript upload:** UTF-8 `.txt` (including UTF-8 BOM), up to **{MAX_TEXT_FILE_BYTES // (1024 * 1024)} MB**
- **Paste / editor text:** Up to **{MAX_TRANSCRIPT_CHARS:,} characters**
- **Exports:** Markdown (`.md`), Word (`.docx`)
            """.strip()
        )
        st.divider()
        st.caption(
            f"Formatting model: `{get_format_model_name()}` (Google Gemini). "
            "Text uploads and pastes do not call an API until you click Generate Document."
        )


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
                if _load_uploaded_txt(uploaded_txt.name, raw_bytes, sig):
                    st.success(f"Loaded `{uploaded_txt.name}` into the transcript editor.")
            elif st.button("Reload original file into editor"):
                if _load_uploaded_txt(uploaded_txt.name, raw_bytes, sig):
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


def render_editor_section() -> None:
    """Render the shared editable transcript and live text metrics."""
    st.subheader("2. Review & Edit Transcript")

    source_label = st.session_state.get("transcript_source_label")
    if source_label:
        st.caption(f"Active source: **{source_label}**")
    else:
        st.caption("No transcript loaded yet. Upload a `.txt` file or paste text above.")

    st.text_area(
        "Editable transcript",
        key="editable_transcript",
        height=240,
        placeholder="Loaded transcript text will appear here for review and editing...",
    )

    current_text = st.session_state["editable_transcript"]
    if not current_text.strip():
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Characters", f"{len(current_text):,}")
    col2.metric("Words", f"{len(current_text.split()):,}")
    col3.metric("Lines", f"{len(current_text.splitlines()):,}")


def render_document_section() -> None:
    """Render style selection, Generate Document trigger, preview, and downloads."""
    st.subheader("3. Format & Export Document")

    selected_style_value = st.radio(
        "Document style",
        options=[style.value for style in DocumentStyle],
        horizontal=True,
        key="document_style",
        help=(
            "Clean Transcript preserves wording, speakers, and timestamps. "
            "Tutorial Notes builds structured sections, code blocks, and key takeaways."
        ),
    )
    selected_style = DocumentStyle(selected_style_value)
    format_model = get_format_model_name()

    st.info(
        f"Clicking **Generate Document** sends the current transcript text to Google Gemini "
        f"(`{format_model}`) to produce your formatted document."
    )

    if st.button("Generate Document", type="primary"):
        current_transcript = st.session_state["editable_transcript"]
        try:
            with st.spinner("Formatting document..."):
                generate_document_into_state(
                    transcript=current_transcript,
                    style=selected_style,
                    model=format_model,
                )
        except (ValueError, DocumentBuilderError) as err:
            st.error(str(err))

    generated_doc: FormattedDocument | None = st.session_state.get("generated_document")
    if generated_doc is None:
        return

    current_snapshot = (st.session_state["editable_transcript"], selected_style.value)
    is_stale = st.session_state.get("generated_snapshot") != current_snapshot

    if is_stale:
        st.warning(
            "You edited the transcript or switched document styles after generating this document. "
            "Click **Generate Document** to regenerate before downloading this revision."
        )

    md_filename = safe_filename(generated_doc.title, "md")
    docx_filename = safe_filename(generated_doc.title, "docx")

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="Download Markdown (.md)",
            data=st.session_state["generated_markdown"].encode("utf-8"),
            file_name=md_filename,
            mime="text/markdown",
            disabled=is_stale,
            use_container_width=True,
        )
    with dl_col2:
        st.download_button(
            label="Download Word (.docx)",
            data=st.session_state["generated_docx_bytes"],
            file_name=docx_filename,
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            disabled=is_stale,
            use_container_width=True,
        )

    preview_col, original_col = st.columns([3, 2])
    with preview_col:
        st.markdown("### Document Preview")
        with st.container(border=True):
            st.markdown(st.session_state["generated_markdown"])
    with original_col:
        st.markdown("### Original Transcript")
        with st.container(border=True):
            original_text = st.session_state.get("original_transcript") or st.session_state["editable_transcript"]
            st.text(original_text)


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
    render_editor_section()
    st.divider()
    render_document_section()


if __name__ == "__main__":
    main()
