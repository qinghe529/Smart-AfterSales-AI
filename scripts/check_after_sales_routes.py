"""Smoke test FAQ, order and handoff routes without calling the LLM."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from after_sales.qa_service import AfterSalesQASystem  # noqa: E402


def main() -> None:
    system = AfterSalesQASystem()
    session_id = str(uuid.uuid4())

    faq_result, faq_route = system.quick_answer(
        "商品没拆封可以七天无理由退货吗",
        session_id=session_id,
        category="return_refund",
    )
    print(f"faq_route={faq_route} answer={faq_result.answer if faq_result else None}")

    order_plan = system.prepare(
        "订单 SA20261105001 的耳机左耳没声音，可以退货吗",
        session_id=session_id,
        category="return_refund",
    )
    print(
        f"order_route={order_plan.route} "
        f"status={order_plan.order_resolution.status if order_plan.order_resolution else None} "
        f"delivered_days_ago={order_plan.order_resolution.fact.delivered_days_ago if order_plan.order_resolution and order_plan.order_resolution.fact else None}"
    )

    complaint, complaint_route = system.quick_answer(
        "我要投诉，还要起诉你们",
        session_id=session_id,
    )
    print(
        f"complaint_route={complaint_route} "
        f"need_human={complaint.need_human if complaint else None}"
    )


if __name__ == "__main__":
    main()
