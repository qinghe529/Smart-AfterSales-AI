"""Validate retrieved evidence before any answer is generated."""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from .constants import HANDOFF_REASONS
from .schemas import Citation, EvidenceDecision


class EvidenceGate:
    def __init__(
        self,
        *,
        min_candidate_count: int = 1,
        rerank_min_score: float | None = None,
        require_current_version: bool = True,
    ):
        self.min_candidate_count = max(1, int(min_candidate_count))
        self.rerank_min_score = rerank_min_score
        self.require_current_version = bool(require_current_version)

    def evaluate(
        self,
        *,
        category: str,
        evidence: Iterable[Citation],
        order_facts: dict | None = None,
        required_slots: set[str] | None = None,
    ) -> EvidenceDecision:
        docs = list(evidence)
        details: list[str] = []

        if not docs:
            return EvidenceDecision(
                passed=False,
                action="handoff",
                reason=HANDOFF_REASONS["NO_EVIDENCE"],
                details=["检索结果为空"],
            )
        if len(docs) < self.min_candidate_count:
            return EvidenceDecision(
                passed=False,
                action="handoff",
                reason=HANDOFF_REASONS["LOW_CONFIDENCE"],
                details=["有效候选文档数量不足"],
            )

        matching = [doc for doc in docs if doc.category == category]
        if not matching:
            return EvidenceDecision(
                passed=False,
                action="handoff",
                reason=HANDOFF_REASONS["NO_EVIDENCE"],
                details=["检索结果与当前业务分类不匹配"],
            )

        scores = [doc.score for doc in matching if doc.score is not None]
        confidence = max(scores) if scores else None
        if (
            self.rerank_min_score is not None
            and confidence is not None
            and confidence < self.rerank_min_score
        ):
            return EvidenceDecision(
                passed=False,
                confidence=confidence,
                action="handoff",
                reason=HANDOFF_REASONS["LOW_CONFIDENCE"],
                details=["重排序最高分低于配置阈值"],
            )

        if self.require_current_version:
            versions: dict[str, set[str]] = defaultdict(set)
            for doc in matching:
                if doc.version:
                    versions[doc.doc_id].add(doc.version)
            conflicts = {
                doc_id: sorted(values)
                for doc_id, values in versions.items()
                if len(values) > 1
            }
            if conflicts:
                return EvidenceDecision(
                    passed=False,
                    confidence=confidence,
                    action="handoff",
                    reason=HANDOFF_REASONS["POLICY_VERSION_CONFLICT"],
                    details=[f"文档 {doc_id} 存在多个版本" for doc_id in conflicts],
                )

        required_slots = required_slots or set()
        if order_facts is not None:
            missing = sorted(
                slot for slot in required_slots if order_facts.get(slot) in (None, "")
            )
            if missing:
                details.append("订单字段缺失: " + ", ".join(missing))

        return EvidenceDecision(
            passed=True,
            confidence=confidence,
            action="answer",
            details=details,
        )
