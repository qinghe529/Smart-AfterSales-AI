"""Run all 20 cases through retrieval, evidence gating and answer generation."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from after_sales.qa_service import AfterSalesQASystem  # noqa: E402


CASES_PATH = PROJECT_ROOT / "docs" / "test-cases" / "after_sales_20.json"
REPORT_DIR = PROJECT_ROOT / "docs" / "evaluation"

DOC_ID_BY_FILE = {
    "return_refund_policy.md": "return-policy-2026",
    "logistics_policy.md": "logistics-policy-2026",
    "warranty_policy.md": "warranty-policy-2026",
    "invoice_policy.md": "invoice-policy-2026",
    "earphone_manual.md": "earphone-manual-2026",
}


def expected_doc_ids(case: dict) -> set[str]:
    result = set()
    for evidence in case.get("expected_evidence", []):
        file_name = evidence.split("#", 1)[0]
        if file_name in DOC_ID_BY_FILE:
            result.add(DOC_ID_BY_FILE[file_name])
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--only", default="")
    args = parser.parse_args()

    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    if args.only:
        requested = {item.strip() for item in args.only.split(",") if item.strip()}
        cases = [case for case in cases if case["id"] in requested]
    if args.limit:
        cases = cases[: args.limit]

    system = AfterSalesQASystem()
    report = []
    started_all = time.time()

    for index, case in enumerate(cases, start=1):
        started = time.time()
        session_id = f"full-{case['id']}-{int(started)}"
        context_data = case.get("context") or {}
        context = system.session_service.get_context(session_id, system.user_id)
        system.session_service.update_context(
            context,
            active_order_no=context_data.get("active_order_no"),
            last_category=case.get("category"),
            last_intent=context_data.get("last_intent"),
        )
        for history_item in context_data.get("history", []):
            system._save_turn(
                session_id=session_id,
                question=history_item.get("question", ""),
                answer=history_item.get("answer", ""),
                intent="history",
                category=case.get("category", "general"),
                route="history",
                citations=[],
                need_human=False,
                handoff_reason=None,
            )

        result = system.answer_once(
            case["query"],
            session_id=session_id,
            category=case.get("category"),
        )
        expected_route = case["expected_route"]
        route_ok = result.route == expected_route
        if (
            not route_ok
            and expected_route == "handoff"
            and result.route == "rag"
            and result.need_human
        ):
            route_ok = True

        expected_ids = expected_doc_ids(case)
        actual_ids = {citation.doc_id for citation in result.citations}
        citation_ok = (
            not expected_ids
            or bool(expected_ids & actual_ids)
            or (result.route == "handoff" and not result.citations)
        )
        answer_ok = bool(result.answer.strip())
        handoff_ok = result.need_human == bool(case.get("expected_need_human"))

        record = {
            "id": case["id"],
            "level": case["level"],
            "query": case["query"],
            "expected_route": expected_route,
            "actual_route": result.route,
            "expected_need_human": bool(case.get("expected_need_human")),
            "actual_need_human": result.need_human,
            "handoff_reason": result.handoff_reason,
            "expected_doc_ids": sorted(expected_ids),
            "actual_citations": [
                item.model_dump(exclude={"content"})
                for item in result.citations
            ],
            "checks": {
                "route": route_ok,
                "answer_present": answer_ok,
                "citation": citation_ok,
                "handoff": handoff_ok,
            },
            "answer": result.answer,
            "elapsed_seconds": round(time.time() - started, 3),
        }
        report.append(record)
        print(
            f"[{index}/{len(cases)}] {case['id']} "
            f"route={result.route}/{expected_route} "
            f"human={result.need_human}/{bool(case.get('expected_need_human'))} "
            f"citations={len(result.citations)} "
            f"elapsed={record['elapsed_seconds']:.2f}s",
            flush=True,
        )

    totals = {
        "case_count": len(report),
        "route_pass_rate": round(
            sum(item["checks"]["route"] for item in report) / len(report),
            4,
        ),
        "answer_present_rate": round(
            sum(item["checks"]["answer_present"] for item in report) / len(report),
            4,
        ),
        "citation_pass_rate": round(
            sum(item["checks"]["citation"] for item in report) / len(report),
            4,
        ),
        "handoff_pass_rate": round(
            sum(item["checks"]["handoff"] for item in report) / len(report),
            4,
        ),
        "total_elapsed_seconds": round(time.time() - started_all, 3),
    }
    payload = {"summary": totals, "cases": report}
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_name = (
        "full_20_report.json"
        if len(report) == 20 and not args.only and not args.limit
        else f"focused_{'-'.join(item['id'] for item in report)}.json"
    )
    output_path = REPORT_DIR / output_name
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(json.dumps(totals, ensure_ascii=False, indent=2))
    print(f"report={output_path}")


if __name__ == "__main__":
    main()
