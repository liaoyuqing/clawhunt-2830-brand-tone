"""AC3: every example is fictional and carries no personal or real-company data."""

from __future__ import annotations

from brand_doc.model import FICTIONAL_MARK, REAL_BRANDS, PII_PATTERNS, check, example_texts


def test_all_examples_carry_fictional_scene_mark(spec):
    items = example_texts(spec)
    assert len(items) == 21
    for item in items:
        assert FICTIONAL_MARK in item["scene"], item["label"] + " 缺少虚构标注"


def test_no_real_brand_in_examples(spec):
    hits = []
    for item in example_texts(spec):
        for brand in REAL_BRANDS:
            if brand in item["text"]:
                hits.append(f"{item['label']} 命中 {brand}")
    assert not hits, hits


def test_no_personal_data_in_examples(spec):
    hits = []
    for item in example_texts(spec):
        for label, pattern in PII_PATTERNS:
            match = pattern.search(item["text"])
            if match:
                hits.append(f"{item['label']} 命中{label}：{match.group(0)}")
    assert not hits, hits


def test_fictional_notice_exists(spec):
    notice = spec["meta"]["fictional_notice"]
    assert FICTIONAL_MARK in notice
    assert len(notice) >= 20


def test_ac3_findings_all_pass(spec):
    findings = [item for item in check(spec) if item["ac"] == "AC3"]
    assert findings
    failed = [item for item in findings if not item["ok"]]
    assert not failed, failed
