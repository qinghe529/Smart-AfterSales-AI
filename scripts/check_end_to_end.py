"""Run one complete after-sales RAG request against local services and Qwen."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from after_sales.qa_service import AfterSalesQASystem  # noqa: E402


def main() -> None:
    system = AfterSalesQASystem()
    result = system.answer_once(
        "质量问题退货需要提供哪些凭证？",
        session_id=str(uuid.uuid4()),
        category="return_refund",
    )
    print(
        json.dumps(
            {
                "route": result.route,
                "category": result.category,
                "need_human": result.need_human,
                "confidence": result.confidence,
                "citations": [
                    item.model_dump(exclude={"content"})
                    for item in result.citations
                ],
                "answer": result.answer,
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )


if __name__ == "__main__":
    main()
