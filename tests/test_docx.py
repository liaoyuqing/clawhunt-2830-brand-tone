"""The rendered DOCX must carry every keyword, scenario and example sentence."""

from __future__ import annotations

from brand_doc.docx_text import extract_text, inspect_docx, normalize
from brand_doc.model import REQUIRED_SCENARIOS, example_texts


def test_docx_has_enough_content(docx_path):
    info = inspect_docx(docx_path)
    assert info["paragraphs"] >= 70
    assert info["tables"] >= 9
    assert info["characters"] >= 6000


def test_docx_has_one_landscape_section(docx_path):
    orientations = [item["orientation"] for item in inspect_docx(docx_path)["sections"]]
    assert orientations.count("landscape") == 1


def test_docx_contains_every_keyword(docx_path, spec):
    text = normalize(extract_text(docx_path))
    for keyword in spec["keywords"]:
        assert normalize(keyword["name"]) in text


def test_docx_contains_five_scenarios(docx_path):
    text = normalize(extract_text(docx_path))
    for scenario in REQUIRED_SCENARIOS:
        assert normalize(scenario) in text


def test_docx_contains_every_example_sentence(docx_path, spec):
    text = normalize(extract_text(docx_path))
    missing = [item["label"] for item in example_texts(spec) if normalize(item["text"]) not in text]
    assert not missing, missing


def test_docx_tone_table_shape(docx_path, spec):
    columns = [str(item) for item in spec["tone"]["columns"]]
    shapes = inspect_docx(docx_path)["table_shapes"]
    tone = [shape for shape in shapes if shape["header"] == columns]
    assert len(tone) == 1
    assert tone[0]["rows"] == 6
    assert tone[0]["cols"] == 6
