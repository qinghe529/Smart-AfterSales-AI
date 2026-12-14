"""Evaluate routing for the 20 business cases without invoking the LLM.

This is the first evaluation pass. It verifies FAQ/order/RAG/handoff routing.
Answer quality and citation quality are evaluated separately after generation.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from after_sales.qa_service import AfterSalesQASystem  # noqa: E402


CASE_PATH = PROJECT_ROOT / "docs" / "test-cases" / "after_sales_20.json"


def main() -> None:
    cases = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    system = AfterSalesQASystem()
    exact = 0
    architecture_pass = 0
    report = []

    for case in cases:
        session_id = f"eval-{case['id']}"
        context_data = case.get("context") or {}
        context = system.session_service.get_context(session_id, system.user_id)
        system.session_service.update_context(
            context,
            active_order_no=context_data.get("active_order_no"),
            last_category=case.get("category"),
            last_intent=None,
        )
        plan = system.prepare(
            case["query"],
            session_id=session_id,
            category=case.get("category"),
        )
        expected = case["expected_route"]

        is_exact = plan.route == expected
        deferred_handoff = (
            expected == "handoff"
            and plan.route == "rag"
            and case.get("expected_need_human")
        )
        is_pass = is_exact or deferred_handoff
        exact += int(is_exact)
        architecture_pass += int(is_pass)
        report.append(
            {
                "id": case["id"],
                "expected": expected,
                "actual": plan.route,
                "status": "exact" if is_exact else ("deferred_handoff" if deferred_handoff else "mismatch"),
            }
        )

    output = {
        "case_count": len(cases),
        "exact_route_accuracy": round(exact / len(cases), 4),
        "architecture_pass_rate": round(architecture_pass / len(cases), 4),
        "results": report,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
