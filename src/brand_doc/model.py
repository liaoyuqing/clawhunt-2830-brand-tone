"""Load and validate the brand personality spec.

The YAML file is the single source of truth; the DOCX, Markdown and JSON
artifacts are all rendered from it. check() returns per-acceptance findings
that the CLI, the tests and the verification script share, so a rule is
written once and enforced everywhere.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

REQUIRED_KEYWORD_COUNT = 4
REQUIRED_SCENARIOS = ("招商邀约", "会员通知", "活动宣传", "客服回复", "投诉处理")
FICTIONAL_MARK = "虚构"
MIN_STATEMENT_CHARS = 10
MIN_EXAMPLE_CHARS = 12
MIN_WHY_CHARS = 8
TOP_LEVEL_KEYS = ("meta", "brand", "keywords", "tone", "rules", "acceptance")

# Well-known real organisations: a hit means the text stopped being fictional.
REAL_BRANDS = (
    "阿里巴巴", "腾讯", "华为", "字节跳动", "京东", "美团", "小米", "联想", "海尔",
    "万科", "碧桂园", "顺丰", "中通", "圆通", "招商银行", "中国平安", "三一重工",
    "富士康", "西门子", "博世", "松下", "丰田", "大众汽车", "宝马", "奔驰",
    "苹果公司", "微软", "谷歌", "亚马逊", "特斯拉", "宁德时代", "比亚迪", "隆基",
    "美的集团", "格力", "中兴", "大疆", "雀巢", "星巴克",
)

# Personal or contact data: brand copy must never carry any of it.
PII_PATTERNS = (
    ("手机号", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("身份证号", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
    ("邮箱", re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}")),
    ("URL", re.compile(r"https?://|www\.", re.IGNORECASE)),
    ("IP 地址", re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")),
    ("长数字串", re.compile(r"(?<!\d)\d{15,19}(?!\d)")),
)


class SpecError(ValueError):
    """Raised when the spec breaks an acceptance rule."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = list(problems)
        super().__init__("品牌规范校验未通过：\n- " + "\n- ".join(self.problems))


def load_spec(path: str | Path) -> dict[str, Any]:
    """Read the YAML spec and fail early on a malformed file."""
    text = Path(path).read_text(encoding="utf-8")
    spec = yaml.safe_load(text)
    if not isinstance(spec, dict):
        raise SpecError(["顶层结构必须是映射（mapping）"])
    missing = [key for key in TOP_LEVEL_KEYS if key not in spec]
    if missing:
        raise SpecError(["缺少顶层字段：" + "、".join(missing)])
    return spec


def example_texts(spec: dict[str, Any]) -> list[dict[str, str]]:
    """Flatten every example sentence, keeping where it came from."""
    items: list[dict[str, str]] = []
    for keyword in spec.get("keywords", []):
        name = str(keyword.get("name", ""))
        for kind, key in (("正例", "positive"), ("反例", "negative")):
            for example in keyword.get(key, []):
                items.append(
                    {
                        "label": f"{name}·{kind}",
                        "scene": str(example.get("scene", "")),
                        "text": str(example.get("text", "")),
                    }
                )
    for scenario in spec.get("tone", {}).get("scenarios", []):
        items.append(
            {
                "label": f"{scenario.get('name', '')}·示例",
                "scene": str(scenario.get("sample_scene", "")),
                "text": str(scenario.get("sample", "")),
            }
        )
    return items


def _short(text: str, limit: int = 28) -> str:
    text = str(text).strip().replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "…"


def _keyword_problems(keyword: dict[str, Any], index: int) -> list[str]:
    problems: list[str] = []
    name = str(keyword.get("name", "")).strip()
    label = f"第 {index} 个关键词「{name or '未命名'}」"
    if not name:
        problems.append(f"{label} 缺少 name")
    for field in ("en", "tagline"):
        if not str(keyword.get(field, "")).strip():
            problems.append(f"{label} 缺少 {field}")
    for field in ("is", "is_not"):
        values = keyword.get(field) or []
        if not values:
            problems.append(f"{label} 的 {field} 为空")
        for value in values:
            if len(str(value).strip()) < MIN_STATEMENT_CHARS:
                problems.append(f"{label} 的 {field} 条目过短：{_short(value)}")
    if len(keyword.get("expressions") or []) < 2:
        problems.append(f"{label} 的「文案中的表现」少于 2 条")
    for field, kind, expected in (("positive", "正例", 2), ("negative", "反例", 2)):
        values = keyword.get(field) or []
        if len(values) != expected:
            problems.append(f"{label} 的{kind}需要 {expected} 条，实际 {len(values)} 条")
    for kind, field in (("正例", "positive"), ("反例", "negative")):
        for example in keyword.get(field) or []:
            text = str(example.get("text", "")).strip()
            scene = str(example.get("scene", "")).strip()
            if len(text) < MIN_EXAMPLE_CHARS:
                problems.append(f"{label} 的{kind}过短：{_short(text)}")
            if FICTIONAL_MARK not in scene:
                problems.append(f"{label} 的{kind}缺少虚构场景标注：{_short(scene) or '空'}")
            if kind == "反例" and len(str(example.get("why", "")).strip()) < MIN_WHY_CHARS:
                problems.append(f"{label} 的反例缺少原因说明：{_short(text)}")
    return problems


def _scenario_problems(spec: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    scenarios = spec.get("tone", {}).get("scenarios", [])
    names = [str(item.get("name", "")).strip() for item in scenarios]
    if tuple(names) != REQUIRED_SCENARIOS:
        problems.append(
            "场景必须且只能按顺序覆盖 "
            + "、".join(REQUIRED_SCENARIOS)
            + "，实际为 "
            + ("、".join(names) if names else "空")
        )
    for scenario in scenarios:
        name = str(scenario.get("name", "")).strip() or "未命名场景"
        if len(scenario.get("points") or []) < 3:
            problems.append(f"场景「{name}」的语气要点少于 3 条")
        if len(scenario.get("avoid") or []) < 2:
            problems.append(f"场景「{name}」的禁用表达少于 2 条")
        for field, label in (("address", "称呼"), ("structure", "结构与长度"), ("goal", "目标")):
            if len(str(scenario.get(field, "")).strip()) < 4:
                problems.append(f"场景「{name}」缺少{label}")
        sample = str(scenario.get("sample", "")).strip()
        if len(sample) < MIN_EXAMPLE_CHARS:
            problems.append(f"场景「{name}」的示例过短")
        if FICTIONAL_MARK not in str(scenario.get("sample_scene", "")):
            problems.append(f"场景「{name}」的示例缺少虚构场景标注")
    return problems


def _fictional_problems(spec: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    notice = str(spec.get("meta", {}).get("fictional_notice", ""))
    if FICTIONAL_MARK not in notice:
        problems.append("meta.fictional_notice 未包含虚构声明")
    for item in example_texts(spec):
        text = item["text"].strip()
        if not text:
            problems.append(f"{item['label']} 的例句为空")
            continue
        for brand in REAL_BRANDS:
            if brand in text:
                problems.append(f"{item['label']} 出现真实主体「{brand}」")
        for label, pattern in PII_PATTERNS:
            match = pattern.search(text)
            if match:
                problems.append(f"{item['label']} 命中{label}：{match.group(0)}")
    return problems


def check(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Return one finding per acceptance item; ok is the verdict."""
    findings: list[dict[str, Any]] = []

    keywords = spec.get("keywords", [])
    ac1_problems: list[str] = []
    if len(keywords) != REQUIRED_KEYWORD_COUNT:
        ac1_problems.append(
            f"关键词数量应为 {REQUIRED_KEYWORD_COUNT}，实际 {len(keywords)}"
        )
    names = [str(item.get("name", "")).strip() for item in keywords]
    if len(set(names)) != len(names):
        ac1_problems.append("关键词名称重复")
    for index, keyword in enumerate(keywords, start=1):
        problems = _keyword_problems(keyword, index)
        ac1_problems.extend(problems)
        findings.append(
            {
                "ac": "AC1",
                "item": f"2.{index} {keyword.get('name', '')}",
                "ok": not problems,
                "detail": (
                    "是 {is_} 条 / 不是 {is_not} 条 / 正例 {pos} 条 / 反例 {neg} 条".format(
                        is_=len(keyword.get("is") or []),
                        is_not=len(keyword.get("is_not") or []),
                        pos=len(keyword.get("positive") or []),
                        neg=len(keyword.get("negative") or []),
                    )
                    if not problems
                    else "；".join(problems)
                ),
            }
        )
    findings.append(
        {
            "ac": "AC1",
            "item": "关键词总数",
            "ok": len(keywords) == REQUIRED_KEYWORD_COUNT and not ac1_problems,
            "detail": f"{len(keywords)} 个关键词"
            if len(keywords) == REQUIRED_KEYWORD_COUNT
            else "；".join(ac1_problems[:3]),
        }
    )

    scenario_problems = _scenario_problems(spec)
    scenarios = spec.get("tone", {}).get("scenarios", [])
    findings.append(
        {
            "ac": "AC2",
            "item": "场景覆盖",
            "ok": not scenario_problems,
            "detail": (
                "、".join(str(item.get("name", "")) for item in scenarios)
                if not scenario_problems
                else "；".join(scenario_problems)
            ),
        }
    )
    for scenario in scenarios:
        name = str(scenario.get("name", ""))
        findings.append(
            {
                "ac": "AC2",
                "item": f"场景 {name}",
                "ok": len(scenario.get("points") or []) >= 3
                and len(scenario.get("avoid") or []) >= 2,
                "detail": "语气要点 {points} 条 / 禁用表达 {avoid} 条 / 示例 {sample} 条".format(
                    points=len(scenario.get("points") or []),
                    avoid=len(scenario.get("avoid") or []),
                    sample=1 if str(scenario.get("sample", "")).strip() else 0,
                ),
            }
        )

    fictional_problems = _fictional_problems(spec)
    items = example_texts(spec)
    marked = sum(1 for item in items if FICTIONAL_MARK in item["scene"])
    findings.append(
        {
            "ac": "AC3",
            "item": "虚构标注",
            "ok": marked == len(items) and bool(items),
            "detail": f"{marked}/{len(items)} 条例句带虚构场景标注",
        }
    )
    findings.append(
        {
            "ac": "AC3",
            "item": "真实主体与个人信息",
            "ok": not fictional_problems,
            "detail": "命中 0 条"
            if not fictional_problems
            else "；".join(fictional_problems[:5]),
        }
    )
    return findings


def validate(spec: dict[str, Any]) -> None:
    """Raise SpecError listing every broken rule."""
    problems: list[str] = []
    for finding in check(spec):
        if not finding["ok"]:
            problems.append(f"[{finding['ac']}] {finding['item']}：{finding['detail']}")
    if problems:
        raise SpecError(problems)


def summary(spec: dict[str, Any]) -> dict[str, int]:
    """Counts used by the CLI and by the delivery write-up."""
    keywords = spec.get("keywords", [])
    scenarios = spec.get("tone", {}).get("scenarios", [])
    items = example_texts(spec)
    return {
        "keywords": len(keywords),
        "is_items": sum(len(item.get("is") or []) for item in keywords),
        "is_not_items": sum(len(item.get("is_not") or []) for item in keywords),
        "expressions": sum(len(item.get("expressions") or []) for item in keywords),
        "positive": sum(len(item.get("positive") or []) for item in keywords),
        "negative": sum(len(item.get("negative") or []) for item in keywords),
        "examples": len(items),
        "scenarios": len(scenarios),
        "tone_points": sum(len(item.get("points") or []) for item in scenarios),
        "tone_avoid": sum(len(item.get("avoid") or []) for item in scenarios),
        "rules": len(spec.get("rules", {}).get("items") or []),
        "replacements": len(spec.get("rules", {}).get("replacements") or []),
        "limits": len(spec.get("rules", {}).get("limits") or []),
    }


def to_payload(spec: dict[str, Any]) -> dict[str, Any]:
    """Machine-readable projection for downstream sites and mini programs."""
    meta = spec.get("meta", {})
    return {
        "schema": "brand-personality/v1",
        "version": meta.get("version"),
        "date": meta.get("date"),
        "fictional": True,
        "fictional_notice": meta.get("fictional_notice"),
        "brand": spec.get("brand", {}),
        "keywords": spec.get("keywords", []),
        "tone": spec.get("tone", {}),
        "rules": spec.get("rules", {}),
    }
