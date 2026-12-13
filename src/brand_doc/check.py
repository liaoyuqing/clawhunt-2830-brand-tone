"""Command line check: run the acceptance rules against the spec."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .model import check, load_spec, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验品牌规范是否满足验收条款")
    parser.add_argument("--spec", default="brand/personality.yaml", help="规范文件路径")
    parser.add_argument("--json", dest="json_path", help="把结果写成 JSON 文件")
    parser.add_argument(
        "--ac",
        dest="ac",
        choices=("AC1", "AC2", "AC3"),
        help="只打印指定验收条款的检查项",
    )
    args = parser.parse_args(argv)

    spec = load_spec(args.spec)
    findings = check(spec)
    counts = summary(spec)
    ok = all(item["ok"] for item in findings)
    shown = [item for item in findings if args.ac is None or item["ac"] == args.ac]

    print("品牌规范校验")
    print(f"规范文件：{Path(args.spec).as_posix()}")
    print("")
    print(f"{'条款':<6}{'检查项':<24}{'结论':<6}说明")
    for item in shown:
        verdict = "通过" if item["ok"] else "失败"
        print(f"{item['ac']:<6}{item['item']:<24}{verdict:<6}{item['detail']}")
    print("")
    print(
        "AC1 关键词：{keywords} 个；是 {is_items} 条 / 不是 {is_not_items} 条；"
        "正例 {positive} 条 / 反例 {negative} 条；文案表现 {expressions} 条".format(**counts)
    )
    print(
        "AC2 场景：{scenarios} 个；语气要点 {tone_points} 条；禁用表达 {tone_avoid} 条".format(**counts)
    )
    print("AC3 例句：{examples} 条；虚构标注与真实主体扫描见上表".format(**counts))
    print("")
    print("RESULT: " + ("PASS" if ok else "FAIL"))

    if args.json_path:
        payload = {
            "spec": Path(args.spec).as_posix(),
            "ok": ok,
            "counts": counts,
            "findings": findings,
        }
        Path(args.json_path).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
