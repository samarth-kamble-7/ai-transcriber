"""Checkpoint 04 end-to-end rehearsal tests covering input paths, styles, exports, and errors."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from docx import Document
from streamlit.testing.v1 import AppTest

import document_builder
from app import MAX_TEXT_FILE_BYTES, MAX_TRANSCRIPT_CHARS, validate_and_decode_txt
from document_builder import (
    CodeBlock,
    DocumentSection,
    DocumentStyle,
    FormattedDocument,
    MissingCredentialsError,
    get_gemini_api_key,
)
from exporters import render_docx, render_markdown, safe_filename

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
SAMPLE_PATH = Path(__file__).resolve().parent.parent / "samples" / "sample_transcript.txt"


def _mock_doc_for_style(style: DocumentStyle) -> FormattedDocument:
    if style == DocumentStyle.CLEAN_TRANSCRIPT:
        return FormattedDocument(
            title="CSV Data Analyst Clean Transcript",
            style=DocumentStyle.CLEAN_TRANSCRIPT,
            sections=[
                DocumentSection(
                    paragraphs=[
                        "[00:00] Speaker 1: Welcome back to the CSV Data Analyst tutorial using Streamlit and Pandas.",
                        "[00:29] Speaker 1: Load the CSV with pd.read_csv(uploaded_file) and compute revenue from quantity and unit_price. [inaudible]",
                    ],
                    code_blocks=[
                        CodeBlock(
                            language="python",
                            code='df["revenue"] = df["quantity"] * df["unit_price"]',
                        )
                    ],
                )
            ],
        )
    return FormattedDocument(
        title="CSV Data Analyst Tutorial Notes",
        style=DocumentStyle.TUTORIAL_NOTES,
        overview="Build a Streamlit and Pandas dashboard to analyze sales CSV revenue.",
        sections=[
            DocumentSection(
                heading="Revenue Calculation",
                paragraphs=["Compute revenue from quantity and unit_price in Pandas."],
                bullet_points=["Check column names: quantity and unit_price."],
                code_blocks=[
                    CodeBlock(
                        language="python",
                        code='df["revenue"] = df["quantity"] * df["unit_price"]',
                    )
                ],
            )
        ],
        key_takeaways=["Preserve technical terms like Streamlit, Pandas, and unit_price."],
    )


@pytest.mark.parametrize(
    "style",
    [DocumentStyle.CLEAN_TRANSCRIPT, DocumentStyle.TUTORIAL_NOTES],
)
def test_end_to_end_rehearsal_for_both_input_paths_and_exports(
    monkeypatch: pytest.MonkeyPatch,
    style: DocumentStyle,
) -> None:
    """Verify both text input paths produce consistent preview, .md, and .docx outputs."""
    sample_text = SAMPLE_PATH.read_text(encoding="utf-8")
    bom_decoded = validate_and_decode_txt("sample_transcript.txt", sample_text.encode("utf-8-sig"))

    class RehearsalFakeProvider:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def format(self, transcript: str, req_style: DocumentStyle, model: str) -> FormattedDocument:
            assert "unit_price" in transcript
            return _mock_doc_for_style(req_style)

    monkeypatch.setattr(document_builder, "GeminiFormattingProvider", RehearsalFakeProvider)

    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.radio[0].set_value("Paste transcript").run()
    at.text_area[0].set_value(bom_decoded).run()
    at.button[0].click().run()

    assert at.session_state["editable_transcript"] == bom_decoded

    at.radio[1].set_value(style.value).run()
    generate_btn = [b for b in at.button if b.label == "Generate Document"][0]
    generate_btn.click().run()

    generated_doc: FormattedDocument = at.session_state["generated_document"]
    md_text: str = at.session_state["generated_markdown"]
    docx_bytes: bytes = at.session_state["generated_docx_bytes"]

    assert md_text == render_markdown(generated_doc)
    opened_doc = Document(io.BytesIO(docx_bytes))
    docx_text = "\n".join(p.text for p in opened_doc.paragraphs if p.text.strip())

    assert generated_doc.title in md_text
    assert generated_doc.title in docx_text
    assert 'df["revenue"] = df["quantity"] * df["unit_price"]' in md_text
    assert 'df["revenue"] = df["quantity"] * df["unit_price"]' in docx_text
    assert safe_filename(generated_doc.title, "docx").endswith(".docx")


def test_rehearsal_error_handling_matrix(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify all user-facing error boundaries report specific messages."""
    with pytest.raises(ValueError, match="Unsupported file type"):
        validate_and_decode_txt("slides.pptx", b"data")

    with pytest.raises(ValueError, match="Invalid text encoding"):
        validate_and_decode_txt("bad.txt", b"\xff\xfe\x00")

    with pytest.raises(ValueError, match="too large"):
        validate_and_decode_txt("big.txt", b"x" * (MAX_TEXT_FILE_BYTES + 1))

    with pytest.raises(ValueError, match="too long"):
        from app import validate_transcript_text

        validate_transcript_text("x" * (MAX_TRANSCRIPT_CHARS + 1))

    monkeypatch.setattr(document_builder, "load_dotenv", lambda **kwargs: False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(MissingCredentialsError, match="GEMINI_API_KEY"):
        get_gemini_api_key()


def test_source_modules_do_not_log_transcripts_or_secrets() -> None:
    """Ensure application modules avoid print/logging calls on user content."""
    root = Path(__file__).resolve().parent.parent
    for module_name in ("app.py", "document_builder.py", "exporters.py"):
        source = (root / module_name).read_text(encoding="utf-8")
        assert "print(" not in source
        assert "logging." not in source
