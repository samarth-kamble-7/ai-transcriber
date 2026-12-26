"""Exporters for rendering a validated FormattedDocument to Markdown and Word DOCX."""

from __future__ import annotations

import io
import re
import unicodedata

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from document_builder import FormattedDocument

_UNSAFE_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_WHITESPACE_RUN = re.compile(r"[\s_]+")
_HYPHEN_RUN = re.compile(r"-{2,}")


def safe_filename(title: str, extension: str, max_stem_length: int = 80) -> str:
    """Derive a cross-platform, Unicode-friendly filename from a document title."""
    ext = extension.lstrip(".").strip().lower()
    normalized = unicodedata.normalize("NFC", title).strip()
    cleaned = _UNSAFE_FILENAME_CHARS.sub("-", normalized)
    cleaned = _WHITESPACE_RUN.sub("-", cleaned)
    cleaned = _HYPHEN_RUN.sub("-", cleaned).strip(".- ")

    if not cleaned:
        cleaned = "document"
    if len(cleaned) > max_stem_length:
        cleaned = cleaned[:max_stem_length].rstrip(".- ") or "document"

    return f"{cleaned}.{ext}" if ext else cleaned


def render_markdown(doc: FormattedDocument) -> str:
    """Render a FormattedDocument to clean GitHub-flavored Markdown."""
    lines: list[str] = [f"# {doc.title}", ""]

    if doc.overview.strip():
        lines.extend(["## Overview", "", doc.overview.strip(), ""])

    for section in doc.sections:
        if section.heading.strip():
            lines.extend([f"## {section.heading.strip()}", ""])

        for paragraph in section.paragraphs:
            text = paragraph.strip()
            if text:
                lines.extend([text, ""])

        if section.bullet_points:
            for item in section.bullet_points:
                item_text = item.strip()
                if item_text:
                    lines.append(f"- {item_text}")
            lines.append("")

        for code_block in section.code_blocks:
            code_text = code_block.code.strip("\n")
            if code_text:
                lang = code_block.language.strip()
                lines.extend([f"```{lang}", code_text, "```", ""])

    if doc.key_takeaways:
        lines.extend(["## Key Takeaways", ""])
        for item in doc.key_takeaways:
            item_text = item.strip()
            if item_text:
                lines.append(f"- {item_text}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _apply_code_shading(paragraph) -> None:
    """Apply subtle light-gray shading to a Word code block paragraph."""
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F4F6F8")
    p_pr.append(shd)


def _add_code_block_docx(word_doc: Document, code: str, language: str = "") -> None:
    """Add a styled monospace code block paragraph to a Word document."""
    if language.strip():
        label = word_doc.add_paragraph()
        label.paragraph_format.space_before = Pt(4)
        label.paragraph_format.space_after = Pt(1)
        label_run = label.add_run(language.strip())
        label_run.bold = True
        label_run.font.size = Pt(8.5)
        label_run.font.color.rgb = RGBColor(0x55, 0x5E, 0x68)

    para = word_doc.add_paragraph()
    para.paragraph_format.left_indent = Inches(0.25)
    para.paragraph_format.right_indent = Inches(0.25)
    para.paragraph_format.space_before = Pt(2)
    para.paragraph_format.space_after = Pt(8)
    _apply_code_shading(para)

    run = para.add_run(code.strip("\n"))
    run.font.name = "Courier New"
    run.font.size = Pt(9.5)


def render_docx(doc: FormattedDocument) -> bytes:
    """Render a FormattedDocument to an editable Word (.docx) binary payload."""
    word_doc = Document()
    word_doc.add_heading(doc.title, level=1)

    if doc.overview.strip():
        word_doc.add_heading("Overview", level=2)
        word_doc.add_paragraph(doc.overview.strip())

    for section in doc.sections:
        if section.heading.strip():
            word_doc.add_heading(section.heading.strip(), level=2)

        for paragraph in section.paragraphs:
            text = paragraph.strip()
            if text:
                word_doc.add_paragraph(text)

        for item in section.bullet_points:
            item_text = item.strip()
            if item_text:
                word_doc.add_paragraph(item_text, style="List Bullet")

        for code_block in section.code_blocks:
            code_text = code_block.code.strip("\n")
            if code_text:
                _add_code_block_docx(word_doc, code_text, code_block.language)

    if doc.key_takeaways:
        word_doc.add_heading("Key Takeaways", level=2)
        for item in doc.key_takeaways:
            item_text = item.strip()
            if item_text:
                word_doc.add_paragraph(item_text, style="List Bullet")

    buffer = io.BytesIO()
    word_doc.save(buffer)
    return buffer.getvalue()
