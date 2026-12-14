"""Merge focused rerun cases into the full evaluation report and recompute metrics."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVAL_DIR = ROOT / "docs" / "evaluation"
FULL = EVAL_DIR / "full_20_report.json"
FOCUSED_FILES = (
    EVAL_DIR / "focused_AS-017-AS-018-AS-020.json",
    EVAL_DIR / "focused_AS-017.json",
)


def main() -> None:
    full = json.loads(FULL.read_text(encoding="utf-8"))
    by_id = {case["id"]: case for case in full["cases"]}
    for path in FOCUSED_FILES:
        if not path.exists():
            continue
        focused = json.loads(path.read_text(encoding="utf-8"))
        for case in focused["cases"]:
            by_id[case["id"]] = case

    cases = [by_id[key] for key in sorted(by_id)]
    summary = {
        "case_count": len(cases),
        "route_pass_rate": round(
            sum(case["checks"]["route"] for case in cases) / len(cases), 4
        ),
        "answer_present_rate": round(
            sum(case["checks"]["answer_present"] for case in cases) / len(cases),
            4,
        ),
        "citation_pass_rate": round(
            sum(case["checks"]["citation"] for case in cases) / len(cases),
            4,
        ),
        "handoff_pass_rate": round(
            sum(case["checks"]["handoff"] for case in cases) / len(cases),
            4,
        ),
        "total_elapsed_seconds": round(
            sum(case["elapsed_seconds"] for case in cases), 3
        ),
        "note": "AS-017/018/020 merged from focused reruns after multi-turn history fix.",
    }
    FULL.write_text(
        json.dumps({"summary": summary, "cases": cases}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
