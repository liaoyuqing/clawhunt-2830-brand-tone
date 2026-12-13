"""Render a Markdown mirror of the brand personality spec."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Sequence

from . import copy as prose


def _cell(value: Any) -> str:
    text = str(value).replace("\n", "；").replace("|", "/")
    return text.strip()


def _table(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    lines = ["| " + " | ".join(_cell(item) for item in headers) + " |"]
    lines.append("|" + "|".join(" --- " for _ in headers) + "|")
    for row in rows:
        lines.append("| " + " | ".join(_cell(item) for item in row) + " |")
    return "\n".join(lines)


def build_markdown(spec: dict[str, Any], target: str | Path) -> Path:
    """Render the spec to Markdown and return its path."""
    meta = spec["meta"]
    brand = spec["brand"]
    out: list[str] = []

    out.append(f"# {meta['title']}")
    out.append("")
    out.append(f"> {meta['subtitle']}　·　{meta['version']}　·　{meta['date']}")
    out.append("")
    out.append(f"**适用范围**：{meta['scope']}")
    out.append("")
    out.append(f"**虚构声明**：{meta['fictional_notice']}")
    out.append("")
    out.append("本文件由 brand/personality.yaml 生成，是 DOCX 的文本镜像；修改请改 YAML 后重新构建。")
    out.append("")

    out.append("## 目录")
    out.append("")
    for number, title, note in (
        ("一", "品牌定位与主张", "定位、主张、关键词分工、写作原则"),
        ("二", "四个个性关键词", "可靠、敏锐、温度、克制"),
        ("三", "语气随场景变化", "五类场景的语气要点"),
        ("四", "通用写作规则", "硬规则、替换表、长度与频率"),
        ("五", "验收自查", "AC 与证据"),
        ("附录 A", "虚构声明与维护", "维护流程与版本记录"),
    ):
        out.append(f"- {number}、{title}：{note}")
    out.append("")

    out.append("## 一、品牌定位与主张")
    out.append("")
    out.append(prose.CHAPTER_1_INTRO)
    out.append("")
    out.append("### 1.1 定位")
    out.append("")
    out.append(f"> {brand['positioning']}")
    out.append("")
    out.append("### 1.2 主张")
    out.append("")
    out.append(f"**{brand['proposition']}**")
    out.append("")
    for note in brand.get("proposition_notes", []):
        out.append(f"- {note}")
    out.append("")
    out.append("### 1.3 四个关键词各回答一个问题")
    out.append("")
    taglines = {item["name"]: item["tagline"] for item in spec["keywords"]}
    out.append(
        _table(
            ["关键词", "回答的问题", "一句话"],
            [[item["name"], item["question"], taglines.get(item["name"], "")] for item in brand.get("keyword_questions", [])],
        )
    )
    out.append("")
    out.append("### 1.4 三条写作原则")
    out.append("")
    for index, principle in enumerate(brand.get("principles", []), start=1):
        out.append(f"{index}. {principle}")
    out.append("")
    out.append("### 1.5 怎么用这份文档")
    out.append("")
    out.append(prose.HOW_TO_USE)
    out.append("")

    out.append("## 二、四个个性关键词")
    out.append("")
    out.append(prose.CHAPTER_2_INTRO)
    out.append("")
    for index, keyword in enumerate(spec["keywords"], start=1):
        out.append(f"### 2.{index} {keyword['name']} {keyword['en']} · {keyword['tagline']}")
        out.append("")
        out.append(f"#### {prose.LABEL_IS}")
        out.append("")
        for value in keyword.get("is", []):
            out.append(f"- {value}")
        out.append("")
        out.append(f"#### {prose.LABEL_IS_NOT}")
        out.append("")
        for value in keyword.get("is_not", []):
            out.append(f"- {value}")
        out.append("")
        out.append(f"#### {prose.LABEL_EXPRESSIONS}")
        out.append("")
        out.append(
            _table(
                ["维度", "做法"],
                [[item["dimension"], item["rule"]] for item in keyword.get("expressions", [])],
            )
        )
        out.append("")
        out.append(f"#### {prose.LABEL_EXAMPLES}")
        out.append("")
        rows = [[prose.LABEL_POSITIVE, item["scene"], item["text"]] for item in keyword.get("positive", [])]
        rows += [[prose.LABEL_NEGATIVE, item["scene"], item["text"]] for item in keyword.get("negative", [])]
        out.append(_table(["类型", "场景", "例句"], rows))
        out.append("")
        out.append("**反例错在哪**")
        out.append("")
        for position, example in enumerate(keyword.get("negative", []), start=1):
            out.append(f"- 反例 {position}：{example['why']}")
        out.append("")

    out.append("## 三、语气随场景变化")
    out.append("")
    out.append(prose.CHAPTER_3_INTRO)
    out.append("")
    rows = []
    for scenario in spec["tone"]["scenarios"]:
        rows.append(
            [
                scenario["name"],
                "；".join(scenario.get("points", [])),
                scenario.get("address", ""),
                scenario.get("structure", ""),
                "；".join(scenario.get("avoid", [])),
                scenario.get("sample", ""),
            ]
        )
    out.append(_table(spec["tone"]["columns"], rows))
    out.append("")
    out.append("表中示例均为虚构场景，仅用于演示语气。")
    out.append("")
    out.append("### 3.6 场景切换检查清单")
    out.append("")
    for item in (
        "这条消息属于哪一类场景？先定场景，再定语气。",
        "去掉所有形容词，信息还完整吗？不完整就补事实，而不是补形容词。",
        "对方读完知道下一步做什么、什么时候做吗？不知道就加一句动作与时限。",
        "把这条消息原样发给另一类会员，会不会冒犯？会，就说明语气没有按场景切换。",
    ):
        out.append(f"- {item}")
    out.append("")

    out.append("## 四、通用写作规则")
    out.append("")
    out.append(prose.CHAPTER_4_INTRO)
    out.append("")
    out.append("### 4.1 六条硬规则")
    out.append("")
    for index, item in enumerate(spec["rules"].get("items", []), start=1):
        out.append(f"{index}. {item}")
    out.append("")
    out.append("### 4.2 用词替换表")
    out.append("")
    out.append(
        _table(
            ["避免", "改用", "原因"],
            [[item["avoid"], item["use"], item["why"]] for item in spec["rules"].get("replacements", [])],
        )
    )
    out.append("")
    out.append("### 4.3 长度与频率")
    out.append("")
    out.append(
        _table(
            ["渠道", "字数上限", "频率"],
            [
                [item["channel"], f"{item['max_chars']} 字", item["frequency"]]
                for item in spec["rules"].get("limits", [])
            ],
        )
    )
    out.append("")

    out.append("## 五、验收自查")
    out.append("")
    out.append(prose.CHAPTER_5_INTRO)
    out.append("")
    out.append(
        _table(
            ["条款", "验收要求", "本文落点", "自查结果"],
            [
                [item["id"], item["requirement"], item["where"], item["result"]]
                for item in spec.get("acceptance", [])
            ],
        )
    )
    out.append("")

    out.append("## 附录 A 虚构声明与维护")
    out.append("")
    out.append(f"**虚构声明**：{meta['fictional_notice']}")
    out.append("")
    out.append("### A.2 维护流程")
    out.append("")
    out.append("1. 修改 brand/personality.yaml。")
    out.append("2. 运行 python scripts/build.py 重新生成 DOCX、Markdown 与 JSON。")
    out.append("3. 运行 python -m pytest -q 与 python scripts/verify_docx.py 复核。")
    out.append("")
    out.append("### A.3 版本记录")
    out.append("")
    out.append(_table(["版本", "日期", "说明"], [["v1.0", meta["date"], "首版：四个关键词、五类场景、通用规则与验收自查"]]))
    out.append("")

    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path
