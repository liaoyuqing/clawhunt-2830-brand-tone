"""Shared fixtures: load the spec once, build the DOCX once per session."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from brand_doc.model import load_spec  # noqa: E402

SPEC_PATH = ROOT / "brand" / "personality.yaml"


@pytest.fixture(scope="session")
def spec() -> dict:
    return load_spec(SPEC_PATH)


@pytest.fixture(scope="session")
def docx_path(spec, tmp_path_factory) -> Path:
    from brand_doc.render_docx import build_docx

    target = tmp_path_factory.mktemp("build") / "brand-personality-v1.docx"
    return build_docx(spec, target)
