"""Render the brand personality DOCX from the validated spec."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from . import copy as prose

FONT_CN = "微软雅黑"
INK = RGBColor(0x22, 0x2B, 0x2A)
ACCENT = RGBColor(0x1B, 0x4D, 0x4A)
MUTED = RGBColor(0x5B, 0x6B, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
WARN = RGBColor(0x8A, 0x3B, 0x2E)
ACCENT_HEX = "1B4D4A"
HEADER_FILL = "1B4D4A"
ZEBRA_FILL = "F3F7F6"
NOTICE_FILL = "EDF4F2"
LINE_HEX = "C9D8D5"


def _font(run, size: float, bold: bool = False, color: RGBColor = INK, italic: bool = False) -> None:
    run.font.name = FONT_CN
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT_CN)


def _page_setup(section, landscape: bool = False) -> None:
    if landscape:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Cm(29.7)
        section.page_height = Cm(21.0)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)
        section.top_margin = Cm(2.2)
        section.bottom_margin = Cm(1.8)
        section.header_distance = Cm(1.0)
        section.footer_distance = Cm(0.9)
    else:
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.4)
        section.right_margin = Cm(2.4)
        section.top_margin = Cm(2.2)
        section.bottom_margin = Cm(2.0)
        section.header_distance = Cm(1.0)
        section.footer_distance = Cm(0.9)


def _setup_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT_CN
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = INK
    normal.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT_CN)
    normal.paragraph_format.line_spacing = 1.35
    normal.paragraph_format.space_after = Pt(3)

    for name, size, color, before, after in (
        ("Heading 1", 17, ACCENT, 6, 8),
        ("Heading 2", 13, ACCENT, 11, 5),
        ("Heading 3", 11, INK, 8, 3),
    ):
        style = doc.styles[name]
        style.font.name = FONT_CN
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT_CN)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True


def _para(
    doc: Document,
    text: str = "",
    size: float = 10.5,
    bold: bool = False,
    color: RGBColor = INK,
    align=None,
    before: float = 0,
    after: float = 4,
    line: float = 1.4,
):
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line
    if align is not None:
        paragraph.alignment = align
    if text:
        _font(paragraph.add_run(text), size, bold, color)
    return paragraph


def _bullet(doc: Document, text: str, size: float = 10.5, color: RGBColor = INK) -> None:
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    fmt.left_indent = Cm(0.65)
    fmt.first_line_indent = Cm(-0.42)
    fmt.space_after = Pt(2)
    fmt.line_spacing = 1.3
    _font(paragraph.add_run("· "), size, True, ACCENT)
    _font(paragraph.add_run(text), size, False, color)


def _left_border(paragraph, color: str = ACCENT_HEX) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "18")
    left.set(qn("w:space"), "8")
    left.set(qn("w:color"), color)
    borders.append(left)
    pPr.append(borders)


def _bottom_border(paragraph, color: str = LINE_HEX) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    pPr.append(borders)


def _shade(cell, fill: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _cell(cell, text: str, size: float, bold: bool, color: RGBColor, align=None) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    if align is not None:
        paragraph.alignment = align
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(1)
    fmt.space_after = Pt(1)
    fmt.line_spacing = 1.25
    for index, line in enumerate(str(text).split("\n")):
        if index:
            paragraph.add_run().add_break()
        _font(paragraph.add_run(line), size, bold, color)


def _no_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def _repeat_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def _cell_margins(table, top: int = 55, bottom: int = 55, left: int = 90, right: int = 90) -> None:
    tblPr = table._tbl.tblPr
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        element = OxmlElement("w:" + side)
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tblPr.append(margins)


def _fixed_layout(table) -> None:
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    table._tbl.tblPr.append(layout)


def _table(
    doc: Document,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    widths_cm: Sequence[float],
    font_size: float = 9,
    header_fill: str = HEADER_FILL,
    header_color: RGBColor = WHITE,
    zebra: bool = True,
    bold_first_col: bool = False,
    row_colors: dict[int, RGBColor] | None = None,
) -> Any:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _fixed_layout(table)
    _cell_margins(table)

    header_row = table.rows[0]
    _no_split(header_row)
    _repeat_header(header_row)
    for index, header in enumerate(headers):
        cell = header_row.cells[index]
        _cell(cell, header, font_size, True, header_color)
        _shade(cell, header_fill)
        cell.width = Cm(widths_cm[index])

    for row_index, values in enumerate(rows):
        row = table.add_row()
        _no_split(row)
        for col_index, value in enumerate(values):
            cell = row.cells[col_index]
            color = INK
            if row_colors and row_index in row_colors:
                color = row_colors[row_index]
            _cell(
                cell,
                value,
                font_size,
                bold_first_col and col_index == 0,
                color,
            )
            if zebra and row_index % 2 == 1:
                _shade(cell, ZEBRA_FILL)
            cell.width = Cm(widths_cm[col_index])

    return table


def _spacer(doc: Document, points: float = 4) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(points)
    paragraph.paragraph_format.line_spacing = 1


def _add_field(paragraph, instruction: str) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    literal = OxmlElement("w:t")
    literal.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, literal, end):
        run._r.append(element)


def _header_footer(doc: Document) -> None:
    section = doc.sections[0]
    section.different_first_page_header_footer = True

    header = section.header
    paragraph = header.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _font(paragraph.add_run("会员空间平台 · 品牌个性与语气 v1.0"), 8.5, False, MUTED)

    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(paragraph.add_run("第 "), 8.5, False, MUTED)
    _add_field(paragraph, "PAGE")
    _font(paragraph.add_run(" 页 / 共 "), 8.5, False, MUTED)
    _add_field(paragraph, "NUMPAGES")
    _font(paragraph.add_run(" 页"), 8.5, False, MUTED)


def _cover(doc: Document, spec: dict[str, Any]) -> None:
    meta = spec["meta"]
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(170)
    _font(paragraph.add_run("会员空间平台"), 30, True, ACCENT)

    _para(doc, "品牌个性与语气关键词", 22, True, INK, after=2)
    _para(doc, str(meta.get("subtitle", "")), 11, False, MUTED, after=10)

    rule = doc.add_paragraph()
    rule.paragraph_format.space_after = Pt(18)
    _bottom_border(rule)

    _table(
        doc,
        ["项目", "内容"],
        [
            ["文档版本", str(meta.get("version", ""))],
            ["发布日期", str(meta.get("date", ""))],
            ["适用范围", str(meta.get("scope", ""))],
            ["维护", str(meta.get("owner", ""))],
        ],
        [3.2, 13.0],
        font_size=9.5,
        header_fill=NOTICE_FILL,
        header_color=ACCENT,
        zebra=False,
    )
    _spacer(doc, 10)

    notice = doc.add_table(rows=1, cols=1)
    notice.style = "Table Grid"
    notice.autofit = False
    _fixed_layout(notice)
    cell = notice.rows[0].cells[0]
    cell.width = Cm(16.2)
    _shade(cell, NOTICE_FILL)
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.line_spacing = 1.35
    _font(paragraph.add_run("虚构声明  "), 9, True, ACCENT)
    _font(paragraph.add_run(str(meta.get("fictional_notice", ""))), 9, False, INK)


def _new_page_heading(doc: Document, text: str, level: int = 1):
    heading = doc.add_heading(text, level=level)
    heading.paragraph_format.page_break_before = True
    return heading


def _toc(doc: Document) -> None:
    _new_page_heading(doc, "目录")
    entries = [
        ("一", "品牌定位与主张", "定位、主张、四个关键词的分工与三条写作原则"),
        ("二", "四个个性关键词", "可靠、敏锐、温度、克制：是 / 不是、文案表现、正反例句"),
        ("三", "语气随场景变化", "招商邀约、会员通知、活动宣传、客服回复、投诉处理"),
        ("四", "通用写作规则", "六条硬规则、用词替换表、长度与频率"),
        ("五", "验收自查", "验收条款、正文落点与脚本校验结果"),
        ("附录 A", "虚构声明与维护", "虚构声明、维护流程与版本记录"),
    ]
    for number, title, note in entries:
        paragraph = doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.space_before = Pt(6)
        fmt.space_after = Pt(0)
        _font(paragraph.add_run(number + "、"), 11, True, ACCENT)
        _font(paragraph.add_run(title), 11, True, INK)
        _para(doc, note, 9, False, MUTED, after=2)


def _chapter_one(doc: Document, spec: dict[str, Any]) -> None:
    _new_page_heading(doc, "一、品牌定位与主张")
    _para(doc, prose.CHAPTER_1_INTRO, 10.5, False, INK, after=8)

    doc.add_heading("1.1 定位", level=2)
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.5)
    paragraph.paragraph_format.space_after = Pt(6)
    _left_border(paragraph)
    _font(paragraph.add_run(str(spec["brand"].get("positioning", ""))), 11.5, False, ACCENT)

    doc.add_heading("1.2 主张", level=2)
    _para(doc, str(spec["brand"].get("proposition", "")), 16, True, ACCENT, after=4)
    for note in spec["brand"].get("proposition_notes", []):
        _bullet(doc, str(note))

    doc.add_heading("1.3 四个关键词各回答一个问题", level=2)
    rows = []
    taglines = {str(item.get("name")): str(item.get("tagline")) for item in spec["keywords"]}
    for item in spec["brand"].get("keyword_questions", []):
        name = str(item.get("name"))
        rows.append([name, str(item.get("question", "")), taglines.get(name, "")])
    _table(doc, ["关键词", "回答的问题", "一句话"], rows, [2.8, 5.0, 8.4], font_size=9.5, bold_first_col=True)
    _spacer(doc)

    doc.add_heading("1.4 三条写作原则", level=2)
    for index, principle in enumerate(spec["brand"].get("principles", []), start=1):
        paragraph = doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.left_indent = Cm(0.8)
        fmt.first_line_indent = Cm(-0.8)
        fmt.space_after = Pt(4)
        _font(paragraph.add_run(f"原则{['一', '二', '三', '四'][index - 1]}  "), 10.5, True, ACCENT)
        _font(paragraph.add_run(str(principle)), 10.5, False, INK)

    doc.add_heading("1.5 怎么用这份文档", level=2)
    _para(doc, prose.HOW_TO_USE, 10.5, False, INK)


def _keyword_section(doc: Document, keyword: dict[str, Any], index: int) -> None:
    name = str(keyword.get("name", ""))
    doc.add_heading(f"2.{index} {name} {keyword.get('en', '')} · {keyword.get('tagline', '')}", level=2)

    doc.add_heading(prose.LABEL_IS, level=3)
    for value in keyword.get("is", []):
        _bullet(doc, str(value))

    doc.add_heading(prose.LABEL_IS_NOT, level=3)
    for value in keyword.get("is_not", []):
        _bullet(doc, str(value), 10.5, WARN)

    doc.add_heading(prose.LABEL_EXPRESSIONS, level=3)
    rows = [[str(item.get("dimension", "")), str(item.get("rule", ""))] for item in keyword.get("expressions", [])]
    _table(doc, ["维度", "做法"], rows, [3.2, 13.0], font_size=9.5, bold_first_col=True)
    _spacer(doc)

    doc.add_heading(prose.LABEL_EXAMPLES, level=3)
    rows = []
    negatives = keyword.get("negative", [])
    for example in keyword.get("positive", []):
        rows.append([prose.LABEL_POSITIVE, str(example.get("scene", "")), str(example.get("text", ""))])
    for example in negatives:
        rows.append([prose.LABEL_NEGATIVE, str(example.get("scene", "")), str(example.get("text", ""))])
    colors = {2: WARN, 3: WARN}
    _table(
        doc,
        ["类型", "场景", "例句"],
        rows,
        [1.8, 4.6, 10.0],
        font_size=9,
        bold_first_col=True,
        row_colors=colors,
    )
    _spacer(doc, 2)

    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(2)
    _font(paragraph.add_run("反例错在哪"), 9.5, True, ACCENT)
    for position, example in enumerate(negatives, start=1):
        _bullet(doc, f"反例 {position}：{example.get('why', '')}", 9.5, INK)


def _chapter_two(doc: Document, spec: dict[str, Any]) -> None:
    _new_page_heading(doc, "二、四个个性关键词")
    _para(doc, prose.CHAPTER_2_INTRO, 10.5, False, INK, after=6)
    for index, keyword in enumerate(spec["keywords"], start=1):
        _keyword_section(doc, keyword, index)


def _chapter_three(doc: Document, spec: dict[str, Any]) -> None:
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    _page_setup(section, landscape=True)

    doc.add_heading("三、语气随场景变化", level=1)
    _para(doc, prose.CHAPTER_3_INTRO, 10, False, INK, after=6)

    rows = []
    for scenario in spec["tone"].get("scenarios", []):
        rows.append(
            [
                str(scenario.get("name", "")),
                "\n".join("· " + str(point) for point in scenario.get("points", [])),
                str(scenario.get("address", "")),
                str(scenario.get("structure", "")),
                "\n".join("· " + str(item) for item in scenario.get("avoid", [])),
                str(scenario.get("sample", "")),
            ]
        )
    _table(
        doc,
        list(spec["tone"].get("columns", [])),
        rows,
        [2.1, 6.0, 3.4, 4.3, 3.6, 6.3],
        font_size=8,
        bold_first_col=True,
    )
    _spacer(doc, 2)
    _para(doc, "表中示例均为虚构场景，仅用于演示语气；真实投放前需替换为企业与会员的真实信息。", 8.5, False, MUTED)

    doc.add_heading("3.6 场景切换检查清单", level=2)
    for item in (
        "这条消息属于哪一类场景？先定场景，再定语气。",
        "去掉所有形容词，信息还完整吗？不完整就补事实，而不是补形容词。",
        "对方读完知道下一步做什么、什么时候做吗？不知道就加一句动作与时限。",
        "把这条消息原样发给另一类会员，会不会冒犯？会，就说明语气没有按场景切换。",
    ):
        _bullet(doc, item, 9.5)

    section = doc.add_section(WD_SECTION.NEW_PAGE)
    _page_setup(section, landscape=False)


def _chapter_four(doc: Document, spec: dict[str, Any]) -> None:
    doc.add_heading("四、通用写作规则", level=1)
    _para(doc, prose.CHAPTER_4_INTRO, 10.5, False, INK, after=6)

    doc.add_heading("4.1 六条硬规则", level=2)
    for index, item in enumerate(spec["rules"].get("items", []), start=1):
        paragraph = doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.left_indent = Cm(0.8)
        fmt.first_line_indent = Cm(-0.8)
        fmt.space_after = Pt(4)
        _font(paragraph.add_run(f"{index}.  "), 10.5, True, ACCENT)
        _font(paragraph.add_run(str(item)), 10.5, False, INK)

    doc.add_heading("4.2 用词替换表", level=2)
    rows = [
        [str(item.get("avoid", "")), str(item.get("use", "")), str(item.get("why", ""))]
        for item in spec["rules"].get("replacements", [])
    ]
    _table(doc, ["避免", "改用", "原因"], rows, [3.4, 8.6, 4.2], font_size=9, bold_first_col=True)
    _spacer(doc)

    doc.add_heading("4.3 长度与频率", level=2)
    rows = [
        [str(item.get("channel", "")), f"{item.get('max_chars', '')} 字", str(item.get("frequency", ""))]
        for item in spec["rules"].get("limits", [])
    ]
    _table(doc, ["渠道", "字数上限", "频率"], rows, [3.6, 3.2, 9.4], font_size=9)


def _mono_line(doc: Document, text: str) -> None:
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    fmt.left_indent = Cm(0.7)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(1)
    fmt.line_spacing = 1.15
    run = paragraph.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    run.font.color.rgb = ACCENT


def _chapter_five(doc: Document, spec: dict[str, Any]) -> None:
    _new_page_heading(doc, "五、验收自查")
    _para(doc, prose.CHAPTER_5_INTRO, 10.5, False, INK, after=6)

    rows = [
        [
            str(item.get("id", "")),
            str(item.get("requirement", "")),
            str(item.get("where", "")),
            str(item.get("result", "")),
        ]
        for item in spec.get("acceptance", [])
    ]
    _table(doc, ["条款", "验收要求", "本文落点", "自查结果"], rows, [1.5, 4.2, 8.0, 2.5], font_size=8.5, bold_first_col=True)
    _spacer(doc)

    _para(doc, "复现方式", 10.5, True, ACCENT, before=6, after=2)
    _para(doc, "在仓库根目录依次执行下列命令，即可重建本文并重新校验：", 9.5, False, MUTED, after=2)
    for command in (
        "pip install -r requirements.txt",
        "python scripts/build.py --pdf",
        "python -m pytest",
        "python scripts/verify_docx.py dist/brand-personality-v1.docx",
    ):
        _mono_line(doc, command)
    _para(
        doc,
        "校验脚本会重新读取本文核对关键词、场景与例句，运行日志见 docs/checks 目录。",
        9.5,
        False,
        MUTED,
        before=4,
    )


def _appendix(doc: Document, spec: dict[str, Any]) -> None:
    heading = doc.add_heading("附录 A 虚构声明与维护", level=1)
    heading.paragraph_format.space_before = Pt(0)
    heading.paragraph_format.space_after = Pt(8)

    doc.add_heading("A.1 虚构声明", level=2)
    _para(doc, str(spec["meta"].get("fictional_notice", "")), 9.5, False, INK)

    doc.add_heading("A.2 维护流程", level=2)
    _para(
        doc,
        "修改 brand/personality.yaml（唯一事实源），依次运行 python scripts/build.py、"
        "python -m pytest、python scripts/verify_docx.py 即可复检全部验收项。",
        9.5,
        False,
        INK,
    )

    doc.add_heading("A.3 版本记录", level=2)
    _para(
        doc,
        "v1.0（"
        + str(spec["meta"].get("date", ""))
        + "）：首版，含四个个性关键词、五类场景语气、通用写作规则与验收自查。",
        9.5,
        False,
        INK,
    )


def build_docx(spec: dict[str, Any], target: str | Path) -> Path:
    """Render the spec to a DOCX file and return its path."""
    document = Document()
    _page_setup(document.sections[0], landscape=False)
    _setup_styles(document)
    _header_footer(document)

    _cover(document, spec)
    _toc(document)
    _chapter_one(document, spec)
    _chapter_two(document, spec)
    _chapter_three(document, spec)
    _chapter_four(document, spec)
    _chapter_five(document, spec)
    _appendix(document, spec)

    properties = document.core_properties
    properties.title = str(spec["meta"].get("title", ""))
    properties.subject = str(spec["meta"].get("subtitle", ""))
    properties.author = str(spec["meta"].get("owner", ""))
    properties.last_modified_by = str(spec["meta"].get("owner", ""))
    properties.comments = "由 brand/personality.yaml 自动生成，请勿直接编辑本文。"
    properties.created = datetime(2026, 12, 13, 10, 0, 0)
    properties.modified = datetime(2026, 12, 13, 10, 0, 0)

    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(path))
    return path
