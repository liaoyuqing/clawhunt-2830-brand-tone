"""Read back a DOCX so checks run against the artifact, not the source data."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.section import WD_ORIENT

_SPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Drop every whitespace character so wrapped DOCX text still compares."""
    return _SPACE.sub("", text)


def extract_text(path: str | Path) -> str:
    document = Document(str(path))
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def inspect_docx(path: str | Path) -> dict[str, Any]:
    """Structural facts: counts, table shapes and page orientation."""
    document = Document(str(path))
    tables = []
    for table in document.tables:
        tables.append(
            {
                "rows": len(table.rows),
                "cols": len(table.columns),
                "header": [cell.text.strip() for cell in table.rows[0].cells],
            }
        )
    sections = []
    for section in document.sections:
        sections.append(
            {
                "orientation": "landscape"
                if section.orientation == WD_ORIENT.LANDSCAPE
                else "portrait",
                "width_cm": round(section.page_width.cm, 1),
                "height_cm": round(section.page_height.cm, 1),
            }
        )
    characters = sum(len(paragraph.text) for paragraph in document.paragraphs)
    characters += sum(len(cell.text) for table in document.tables for row in table.rows for cell in row.cells)
    return {
        "paragraphs": len(document.paragraphs),
        "tables": len(document.tables),
        "table_shapes": tables,
        "sections": sections,
        "characters": characters,
    }
