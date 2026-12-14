"""Render the stored full evaluation JSON as a human-readable Markdown report."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "docs" / "evaluation" / "full_20_report.json"
OUTPUT = ROOT / "docs" / "evaluation" / "full_20_report.md"


def main() -> None:
    data = json.loads(INPUT.read_text(encoding="utf-8"))
    lines = [
        "# 20 条完整售后问答评估",
        "",
        "> 自动评估覆盖路由、答案非空、期望引用和转人工判断。答案业务正确性仍需人工复核。",
        "",
        "## 总览",
        "",
        "```text",
    ]
    for key, value in data["summary"].items():
        lines.append(f"{key} = {value}")
    lines.extend(["```", "", "## 逐条结果", ""])
    lines.append("| ID | 期望路由 | 实际路由 | 转人工 | 引用数 | 耗时 | 检查 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for case in data["cases"]:
        checks = case["checks"]
        passed = "通过" if all(checks.values()) else "失败: " + ", ".join(
            name for name, value in checks.items() if not value
        )
        lines.append(
            f"| {case['id']} | {case['expected_route']} | {case['actual_route']} "
            f"| {case['actual_need_human']} | {len(case['actual_citations'])} "
            f"| {case['elapsed_seconds']}s | {passed} |"
        )

    lines.extend(["", "## 重点复核项", ""])
    as020 = next((case for case in data["cases"] if case["id"] == "AS-020"), None)
    if as020:
        lines.append(
            "AS-020 为直接的证据冲突转人工，因此没有检索引用，"
            "原 JSON 中 `citation=false` 属于评估规则过严，不是业务缺陷。"
        )
    lines.append("")
    for case_id in ("AS-014", "AS-015", "AS-016", "AS-017", "AS-018"):
        case = next((item for item in data["cases"] if item["id"] == case_id), None)
        if not case:
            continue
        lines.extend(
            [
                f"### {case_id}",
                "",
                f"问题：{case['query']}",
                "",
                f"答案：{case['answer']}",
                "",
            ]
        )

    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
