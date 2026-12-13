"""Verify the rendered DOCX (and optional PDF) against the spec.

The point is to read the artifact, not the YAML: every keyword, scenario and
example sentence must be findable inside the generated document.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from brand_doc.docx_text import extract_text, inspect_docx, normalize  # noqa: E402
from brand_doc.model import REQUIRED_SCENARIOS, example_texts, load_spec  # noqa: E402

MIN_PARAGRAPHS = 70
MIN_TABLES = 9


def _check(name: str, ok: bool, detail: str) -> bool:
    print(f"{'通过' if ok else '失败'}  {name}：{detail}")
    return ok


def _pdf_facts(pdf_path: Path) -> tuple[int, str]:
    try:
        import fitz  # type: ignore

        with fitz.open(str(pdf_path)) as document:
            text = "".join(page.get_text() for page in document)
            return document.page_count, text
    except ImportError:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        text = "".join(page.extract_text() or "" for page in reader.pages)
        return len(reader.pages), text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验成品文档")
    parser.add_argument("docx", help="DOCX 路径")
    parser.add_argument("--pdf", help="可选 PDF 路径，同时校验页数与文字")
    parser.add_argument("--spec", default=str(ROOT / "brand" / "personality.yaml"))
    args = parser.parse_args(argv)

    spec = load_spec(args.spec)
    docx_path = Path(args.docx)
    info = inspect_docx(docx_path)
    text = normalize(extract_text(docx_path))

    ok = True
    ok &= _check(
        "DOCX 结构",
        info["paragraphs"] >= MIN_PARAGRAPHS and info["tables"] >= MIN_TABLES,
        "段落 {paragraphs} / 表格 {tables} / 字符 {characters}".format(**info),
    )
    landscape = [item for item in info["sections"] if item["orientation"] == "landscape"]
    ok &= _check(
        "横向页面",
        len(landscape) == 1,
        "横向节 {landscape} 个 / 总节 {total} 个".format(
            landscape=len(landscape), total=len(info["sections"])
        ),
    )

    for keyword in spec["keywords"]:
        name = normalize(str(keyword["name"]))
        ok &= _check("关键词 " + str(keyword["name"]), name in text, "标题与正文可检索")

    for scenario in REQUIRED_SCENARIOS:
        ok &= _check("场景 " + scenario, normalize(scenario) in text, "出现在场景语气表")

    examples = example_texts(spec)
    missing = [item["label"] for item in examples if normalize(item["text"]) not in text]
    ok &= _check(
        "例句逐条落地",
        not missing,
        f"{len(examples) - len(missing)}/{len(examples)} 条可在 DOCX 中定位"
        + ("；缺失：" + "、".join(missing[:3]) if missing else ""),
    )

    tone_columns = [str(item) for item in spec["tone"]["columns"]]
    tone_table = None
    for shape in info["table_shapes"]:
        if shape["header"] == tone_columns:
            tone_table = shape
            break
    ok &= _check(
        "场景表结构",
        bool(tone_table) and tone_table["rows"] == 6 and tone_table["cols"] == 6,
        "未找到"
        if not tone_table
        else "表头 {header}，行 {rows}，列 {cols}".format(
            header="、".join(tone_table["header"]),
            rows=tone_table["rows"],
            cols=tone_table["cols"],
        ),
    )

    if args.pdf:
        pdf_path = Path(args.pdf)
    else:
        pdf_path = Path(args.docx).with_suffix(".pdf")

    if args.pdf or pdf_path.exists():
        pages, pdf_text = _pdf_facts(pdf_path)
        flat = normalize(pdf_text)
        present = all(normalize(str(item["name"])) in flat for item in spec["keywords"])
        present = present and all(normalize(name) in flat for name in REQUIRED_SCENARIOS)
        ok &= _check("PDF", pages >= 6 and present, f"页数 {pages}；关键词与场景可检索：{present}")

    print("")
    print("RESULT: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
