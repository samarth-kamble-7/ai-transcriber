"""Checkpoint 02 tests for Gemini document formatting, exporters, staleness, and error handling."""

from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace

import httpx2
import pytest
from docx import Document
from google.genai import errors as genai_errors
from streamlit.testing.v1 import AppTest

import document_builder
from document_builder import (
    CodeBlock,
    DocumentBuilderError,
    DocumentSection,
    DocumentStyle,
    FormattedDocument,
    GeminiFormattingProvider,
    MissingCredentialsError,
    build_formatting_instructions,
    format_transcript,
    get_gemini_api_key,
)
from exporters import render_docx, render_markdown, safe_filename

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
SAMPLE_PATH = Path(__file__).resolve().parent.parent / "samples" / "sample_transcript.txt"


def _sample_tutorial_doc() -> FormattedDocument:
    return FormattedDocument(
        title="CSV Data Analyst: Café & Pandas Tutorial",
        style=DocumentStyle.TUTORIAL_NOTES,
        overview="Build a Streamlit dashboard with Pandas to analyze sales CSV revenue.",
        sections=[
            DocumentSection(
                heading="Setup and Revenue Calculation",
                paragraphs=[
                    "Speaker 1 installs Streamlit and Pandas, then creates app.py.",
                    "Load the uploaded CSV with Pandas and compute revenue using quantity and unit_price.",
                ],
                bullet_points=[
                    "Check column names: quantity and unit_price.",
                    "Handle missing values before displaying metrics [inaudible].",
                ],
                code_blocks=[
                    CodeBlock(
                        language="python",
                        code='df["revenue"] = df["quantity"] * df["unit_price"]',
                    )
                ],
            )
        ],
        key_takeaways=[
            "Preserve exact column names like unit_price.",
            "Preview the app locally with Streamlit.",
        ],
    )


def test_formatted_document_validation_rejects_empty_title_or_body() -> None:
    with pytest.raises(ValueError, match="non-empty title"):
        FormattedDocument(
            title="   ",
            style=DocumentStyle.CLEAN_TRANSCRIPT,
            sections=[DocumentSection(paragraphs=["Hello"])],
        )

    with pytest.raises(ValueError, match="no content"):
        FormattedDocument(
            title="Empty Doc",
            style=DocumentStyle.TUTORIAL_NOTES,
            sections=[],
        )


def test_instructions_cover_clean_transcript_and_tutorial_notes() -> None:
    clean_prompt = build_formatting_instructions(DocumentStyle.CLEAN_TRANSCRIPT)
    assert "speaker labels" in clean_prompt.lower()
    assert "timestamps" in clean_prompt.lower()
    assert "[unclear]" in clean_prompt

    notes_prompt = build_formatting_instructions(DocumentStyle.TUTORIAL_NOTES)
    assert "overview" in notes_prompt.lower()
    assert "key_takeaways" in notes_prompt.lower()
    assert "verbatim" in notes_prompt.lower()


def test_missing_api_key_raises_specific_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(document_builder, "load_dotenv", lambda **kwargs: False)
    monkeypatch.setenv("GEMINI_API_KEY", "your-gemini-api-key-here")

    with pytest.raises(MissingCredentialsError, match="GEMINI_API_KEY"):
        get_gemini_api_key()


def test_provider_errors_map_to_user_friendly_messages() -> None:
    dummy_request = httpx2.Request("POST", "https://generativelanguage.googleapis.com/v1beta/models")

    class FailingModels:
        def __init__(self, exc: Exception | None = None, parsed=None, text: str = "") -> None:
            self._exc = exc
            self._parsed = parsed
            self._text = text

        def generate_content(self, **kwargs):
            if self._exc is not None:
                raise self._exc
            return SimpleNamespace(parsed=self._parsed, text=self._text)

    auth_provider = GeminiFormattingProvider(
        client=SimpleNamespace(
            models=FailingModels(
                genai_errors.ClientError(401, {"error": {"message": "API key invalid"}})
            )
        )
    )
    with pytest.raises(DocumentBuilderError, match="authentication failed"):
        auth_provider.format("hello", DocumentStyle.CLEAN_TRANSCRIPT, "gemini-3.5-flash-lite")

    rate_provider = GeminiFormattingProvider(
        client=SimpleNamespace(
            models=FailingModels(
                genai_errors.ClientError(429, {"error": {"message": "Resource exhausted"}})
            )
        )
    )
    with pytest.raises(DocumentBuilderError, match="rate limit"):
        rate_provider.format("hello", DocumentStyle.CLEAN_TRANSCRIPT, "gemini-3.5-flash-lite")

    server_provider = GeminiFormattingProvider(
        client=SimpleNamespace(
            models=FailingModels(
                genai_errors.ServerError(503, {"error": {"message": "Unavailable"}})
            )
        )
    )
    with pytest.raises(DocumentBuilderError, match="temporary server error"):
        server_provider.format("hello", DocumentStyle.CLEAN_TRANSCRIPT, "gemini-3.5-flash-lite")

    conn_provider = GeminiFormattingProvider(
        client=SimpleNamespace(
            models=FailingModels(httpx2.ConnectError("connect failed", request=dummy_request))
        )
    )
    with pytest.raises(DocumentBuilderError, match="network or timeout"):
        conn_provider.format("hello", DocumentStyle.CLEAN_TRANSCRIPT, "gemini-3.5-flash-lite")

    empty_provider = GeminiFormattingProvider(
        client=SimpleNamespace(models=FailingModels(parsed=None, text=""))
    )
    with pytest.raises(DocumentBuilderError, match="did not return a structured document"):
        empty_provider.format("hello", DocumentStyle.CLEAN_TRANSCRIPT, "gemini-3.5-flash-lite")


def test_markdown_and_docx_parity_and_real_word_styles() -> None:
    doc = _sample_tutorial_doc()
    md_text = render_markdown(doc)
    docx_bytes = render_docx(doc)

    opened_doc = Document(io.BytesIO(docx_bytes))
    paragraphs = [(p.text, p.style.name) for p in opened_doc.paragraphs if p.text.strip()]
    docx_full_text = "\n".join(text for text, _ in paragraphs)

    expected_snippets = [
        "CSV Data Analyst: Café & Pandas Tutorial",
        "Overview",
        "Build a Streamlit dashboard with Pandas to analyze sales CSV revenue.",
        "Setup and Revenue Calculation",
        "Check column names: quantity and unit_price.",
        'df["revenue"] = df["quantity"] * df["unit_price"]',
        "Key Takeaways",
        "Preserve exact column names like unit_price.",
    ]
    for snippet in expected_snippets:
        assert snippet in md_text
        assert snippet in docx_full_text

    style_by_text = dict(paragraphs)
    assert style_by_text["CSV Data Analyst: Café & Pandas Tutorial"] == "Heading 1"
    assert style_by_text["Overview"] == "Heading 2"
    assert style_by_text["Setup and Revenue Calculation"] == "Heading 2"
    assert style_by_text["Key Takeaways"] == "Heading 2"
    assert style_by_text["Check column names: quantity and unit_price."] == "List Bullet"
    assert style_by_text["Preserve exact column names like unit_price."] == "List Bullet"


def test_safe_filename_supports_unicode_and_strips_unsafe_chars() -> None:
    assert (
        safe_filename("CSV Data Analyst: Café / Pandas Tutorial?", "docx")
        == "CSV-Data-Analyst-Café-Pandas-Tutorial.docx"
    )
    assert safe_filename("///:::***", "md") == "document.md"


def test_format_transcript_with_mock_provider() -> None:
    class FakeProvider:
        def format(self, transcript: str, style: DocumentStyle, model: str) -> FormattedDocument:
            assert "unit_price" in transcript
            return _sample_tutorial_doc()

    sample_text = SAMPLE_PATH.read_text(encoding="utf-8")
    doc = format_transcript(sample_text, DocumentStyle.TUTORIAL_NOTES, provider=FakeProvider())
    assert doc.title == "CSV Data Analyst: Café & Pandas Tutorial"
    assert doc.style == DocumentStyle.TUTORIAL_NOTES


def test_streamlit_generate_cache_and_staleness_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    """AppTest verifies explicit generation, rerun caching, and staleness warnings."""
    call_count = 0
    sample_doc = _sample_tutorial_doc()

    class CountingFakeProvider:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def format(self, transcript: str, style: DocumentStyle, model: str) -> FormattedDocument:
            nonlocal call_count
            call_count += 1
            return sample_doc.model_copy(update={"style": style})

    monkeypatch.setattr(document_builder, "GeminiFormattingProvider", CountingFakeProvider)

    sample_text = SAMPLE_PATH.read_text(encoding="utf-8")
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()

    at.radio[0].set_value("Paste transcript").run()
    at.text_area[0].set_value(sample_text).run()
    at.button[0].click().run()

    at.radio[1].set_value(DocumentStyle.TUTORIAL_NOTES.value).run()
    generate_btn = [b for b in at.button if b.label == "Generate Document"][0]
    generate_btn.click().run()

    assert call_count == 1
    assert at.session_state["generated_document"] is not None
    assert "CSV Data Analyst: Café & Pandas Tutorial" in at.session_state["generated_markdown"]
    assert len(at.warning) == 0

    # Extra rerun must NOT trigger another model call
    at.run()
    assert call_count == 1

    # Switching style marks the generated document stale and asks to regenerate
    at.radio[1].set_value(DocumentStyle.CLEAN_TRANSCRIPT.value).run()
    assert call_count == 1
    assert len(at.warning) == 1
    assert "regenerate" in at.warning[0].value.lower()

    # Switch back -> warning clears without another API call
    at.radio[1].set_value(DocumentStyle.TUTORIAL_NOTES.value).run()
    assert len(at.warning) == 0

    # Editing the transcript also marks the result stale
    editor = [t for t in at.text_area if t.label == "Editable transcript"][0]
    editor.set_value(sample_text + "\nAdded note.").run()
    assert len(at.warning) == 1
    assert "regenerate" in at.warning[0].value.lower()

    # Loading a fresh pasted transcript clears stale generated results
    at.button[0].click().run()
    assert at.session_state["generated_document"] is None
