"""Build DOCX, Markdown and JSON from the brand personality spec."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from brand_doc.model import SpecError, load_spec, summary, to_payload, validate  # noqa: E402
from brand_doc.render_docx import build_docx  # noqa: E402
from brand_doc.render_md import build_markdown  # noqa: E402

SOFFICE_ENV_KEYS = ("PROGRAMFILES", "PROGRAMFILES(X86)", "ProgramW6432")


def soffice_candidates() -> list[str]:
    """候选可执行路径只由环境变量推导，不在代码里写死任何本机绝对路径。"""
    candidates: list[str] = []
    for key in SOFFICE_ENV_KEYS:
        base = os.environ.get(key)
        if base:
            candidates.append(os.path.join(base, "LibreOffice", "program", "soffice.exe"))
    return candidates


def find_soffice() -> str | None:
    configured = os.environ.get("SOFFICE")
    if configured and Path(configured).exists():
        return configured
    found = shutil.which("soffice")
    if found:
        return found
    for candidate in soffice_candidates():
        if Path(candidate).exists():
            return candidate
    return None


def convert_pdf(soffice: str, docx_path: Path, out_dir: Path) -> Path:
    """Convert the DOCX to PDF with LibreOffice in headless mode."""
    result = subprocess.run(
        [
            soffice,
            "--headless",
            "--norestore",
            "--convert-to",
            "pdf",
            "--outdir",
            str(out_dir),
            str(docx_path),
        ],
        capture_output=True,
        text=True,
        timeout=240,
    )
    pdf_path = out_dir / (docx_path.stem + ".pdf")
    if result.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(
            "PDF 转换失败：" + ((result.stderr or result.stdout).strip()[:400] or "无输出")
        )
    return pdf_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成品牌个性文档")
    parser.add_argument("--spec", default=str(ROOT / "brand" / "personality.yaml"))
    parser.add_argument("--out", default=str(ROOT / "deliverables"), help="DOCX 与 JSON 输出目录")
    parser.add_argument("--md", default=str(ROOT / "docs" / "brand-personality.md"))
    parser.add_argument("--pdf", action="store_true", help="同时用 LibreOffice 生成 PDF")
    args = parser.parse_args(argv)

    spec = load_spec(args.spec)
    try:
        validate(spec)
    except SpecError as error:
        for problem in error.problems:
            print("校验失败：" + problem)
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    docx_path = build_docx(spec, out_dir / "brand-personality-v1.docx")
    md_path = build_markdown(spec, args.md)
    json_path = out_dir / "brand-personality.json"
    payload = to_payload(spec)
    json_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    round_trip = json.loads(json_path.read_text(encoding="utf-8"))
    if round_trip != payload:
        print("JSON 回读与规范不一致")
        return 3

    counts = summary(spec)
    print("构建完成")
    print(f"规范文件：{Path(args.spec).relative_to(ROOT).as_posix()}")
    print(f"DOCX：{docx_path.relative_to(ROOT).as_posix()}（{docx_path.stat().st_size} 字节）")
    print(f"Markdown：{md_path.relative_to(ROOT).as_posix()}（{md_path.stat().st_size} 字节）")
    print(f"JSON：{json_path.relative_to(ROOT).as_posix()}（{json_path.stat().st_size} 字节）")

    if args.pdf:
        soffice = find_soffice()
        if not soffice:
            print("PDF：未找到 LibreOffice，跳过（DOCX 已是有效交付格式）")
        else:
            pdf_path = convert_pdf(soffice, docx_path, out_dir)
            print(
                f"PDF：{pdf_path.relative_to(ROOT).as_posix()}（{pdf_path.stat().st_size} 字节）"
            )

    print(
        "统计：关键词 {keywords} 个；是 {is_items} / 不是 {is_not_items}；"
        "正例 {positive} / 反例 {negative}；场景 {scenarios} 个；"
        "语气要点 {tone_points} 条；例句 {examples} 条".format(**counts)
    )
    print("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
