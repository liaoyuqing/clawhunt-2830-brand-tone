"""AC1: four keywords, each with 是 / 不是 and two positive plus two negative examples."""

from __future__ import annotations

import pytest

from brand_doc.model import FICTIONAL_MARK, check


def test_four_keywords_with_unique_names(spec):
    names = [item["name"] for item in spec["keywords"]]
    assert len(names) == 4
    assert len(set(names)) == 4
    assert names == ["可靠", "敏锐", "温度", "克制"]


def test_each_keyword_defines_is_and_is_not(spec):
    for keyword in spec["keywords"]:
        assert keyword["is"], keyword["name"] + " 缺少「是什么」"
        assert keyword["is_not"], keyword["name"] + " 缺少「不是什么」"
        assert all(len(item) >= 10 for item in keyword["is"])
        assert all(len(item) >= 10 for item in keyword["is_not"])


@pytest.mark.parametrize("index", range(4))
def test_each_keyword_has_two_positive_and_two_negative(spec, index):
    keyword = spec["keywords"][index]
    assert len(keyword["positive"]) == 2, keyword["name"] + " 正例数量不是 2"
    assert len(keyword["negative"]) == 2, keyword["name"] + " 反例数量不是 2"


def test_each_negative_explains_why(spec):
    for keyword in spec["keywords"]:
        for example in keyword["negative"]:
            assert len(example["why"]) >= 8, keyword["name"] + " 反例缺少原因"


def test_each_keyword_has_expression_rules(spec):
    for keyword in spec["keywords"]:
        assert len(keyword["expressions"]) >= 3
        for item in keyword["expressions"]:
            assert item["dimension"] and item["rule"]


def test_ac1_findings_all_pass(spec):
    findings = [item for item in check(spec) if item["ac"] == "AC1"]
    assert findings
    failed = [item for item in findings if not item["ok"]]
    assert not failed, failed


def test_positive_examples_are_marked_fictional(spec):
    for keyword in spec["keywords"]:
        for example in keyword["positive"]:
            assert FICTIONAL_MARK in example["scene"]
            assert len(example["text"]) >= 12
