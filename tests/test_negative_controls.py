"""Negative controls: prove the acceptance checks can fail."""

from __future__ import annotations

import copy

import pytest

from brand_doc.model import SpecError, validate


def _clone(spec):
    return copy.deepcopy(spec)


def test_missing_negative_example_fails_ac1(spec):
    broken = _clone(spec)
    broken["keywords"][0]["negative"].pop()
    with pytest.raises(SpecError) as error:
        validate(broken)
    assert "AC1" in str(error.value)
    assert "反例" in str(error.value)


def test_missing_is_not_fails_ac1(spec):
    broken = _clone(spec)
    broken["keywords"][1]["is_not"] = []
    with pytest.raises(SpecError) as error:
        validate(broken)
    assert "AC1" in str(error.value)


def test_extra_scenario_fails_ac2(spec):
    broken = _clone(spec)
    broken["tone"]["scenarios"][0]["name"] = "渠道合作"
    with pytest.raises(SpecError) as error:
        validate(broken)
    assert "AC2" in str(error.value)


def test_real_brand_fails_ac3(spec):
    broken = _clone(spec)
    broken["keywords"][0]["positive"][0]["text"] += "（参考华为的做法）"
    with pytest.raises(SpecError) as error:
        validate(broken)
    assert "AC3" in str(error.value)
    assert "华为" in str(error.value)


def test_phone_number_fails_ac3(spec):
    broken = _clone(spec)
    broken["tone"]["scenarios"][2]["sample"] += "报名电话 13800138000。"
    with pytest.raises(SpecError) as error:
        validate(broken)
    assert "手机号" in str(error.value)


def test_missing_fictional_mark_fails_ac3(spec):
    broken = _clone(spec)
    broken["keywords"][2]["positive"][0]["scene"] = "某个真实场景"
    with pytest.raises(SpecError) as error:
        validate(broken)
    assert "虚构" in str(error.value)
