"""AC2: the tone table covers exactly the five required scenarios."""

from __future__ import annotations

import pytest

from brand_doc.model import REQUIRED_SCENARIOS, check


def test_scenarios_match_required_list(spec):
    names = tuple(item["name"] for item in spec["tone"]["scenarios"])
    assert names == REQUIRED_SCENARIOS


@pytest.mark.parametrize("index", range(5))
def test_each_scenario_has_points_and_avoid(spec, index):
    scenario = spec["tone"]["scenarios"][index]
    assert len(scenario["points"]) >= 3
    assert len(scenario["avoid"]) >= 2
    assert len(scenario["structure"]) >= 4
    assert len(scenario["address"]) >= 4


def test_tone_table_has_six_columns(spec):
    assert len(spec["tone"]["columns"]) == 6


def test_each_scenario_sample_is_short_enough(spec):
    limits = {"招商邀约": 300, "会员通知": 120, "活动宣传": 200, "客服回复": 150, "投诉处理": 200}
    for scenario in spec["tone"]["scenarios"]:
        assert len(scenario["sample"]) <= limits[scenario["name"]], scenario["name"] + " 示例超长"


def test_ac2_findings_all_pass(spec):
    findings = [item for item in check(spec) if item["ac"] == "AC2"]
    assert findings
    failed = [item for item in findings if not item["ok"]]
    assert not failed, failed
