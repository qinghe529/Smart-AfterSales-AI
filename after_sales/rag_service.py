"""After-sales RAG retrieval strategies and grounded answer generation."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from base.config import config
from base.logger import logger

from .constants import (
    LEGACY_STRATEGY_ALIASES,
    STRATEGY_BACKTRACKING,
    STRATEGY_DIRECT,
    STRATEGY_HYDE,
    STRATEGY_SUBQUERY,
)
from .prompts import (
    SYSTEM_PROMPT,
    answer_prompt,
    backtracking_prompt,
    general_prompt,
    hyde_prompt,
    strategy_prompt,
    subquery_prompt,
)
from .schemas import Citation


class AfterSalesRAGService:
    def __init__(self, vector_store: Any, llm: Any):
        self.vector_store = vector_store
        self.llm = llm

    @staticmethod
    def normalize_strategy(value: str) -> str:
        text = (value or "").strip()
        for strategy in (
            STRATEGY_DIRECT,
            STRATEGY_HYDE,
            STRATEGY_SUBQUERY,
            STRATEGY_BACKTRACKING,
        ):
            if strategy in text.lower():
                return strategy
        return LEGACY_STRATEGY_ALIASES.get(text, STRATEGY_DIRECT)

    def select_strategy(self, query: str) -> str:
        try:
            raw = self.llm.complete(
                strategy_prompt(query),
                system=SYSTEM_PROMPT,
            )
            strategy = self.normalize_strategy(raw)
            logger.info("Selected retrieval strategy: %s", strategy)
            return strategy
        except Exception as exc:
            logger.warning("Strategy selection failed, using direct: %s", exc)
            return STRATEGY_DIRECT

    def _retrieve(self, query: str, category: str) -> list[Any]:
        return self.vector_store.hybrid_search_with_rerank(
            query,
            k=config.RETRIEVAL_K,
            category=category,
        )

    def _deduplicate(self, documents: list[Any]) -> list[Any]:
        unique: dict[tuple[str, str], Any] = {}
        for doc in documents:
            metadata = doc.metadata or {}
            key = (
                str(metadata.get("doc_id", "")),
                str(metadata.get("parent_id", doc.page_content)),
            )
            current = unique.get(key)
            if current is None:
                unique[key] = doc
            elif (doc.metadata.get("score") or float("-inf")) > (
                current.metadata.get("score") or float("-inf")
            ):
                unique[key] = doc
        return list(unique.values())

    def retrieve(self, query: str, category: str, strategy: str) -> list[Any]:
        try:
            if strategy == STRATEGY_HYDE:
                hypothetical = self.llm.complete(
                    hyde_prompt(query),
                    system=SYSTEM_PROMPT,
                )
                documents = self._retrieve(hypothetical or query, category)
            elif strategy == STRATEGY_SUBQUERY:
                generated = self.llm.complete(
                    subquery_prompt(query, config.MAX_SUBQUERIES),
                    system=SYSTEM_PROMPT,
                )
                subqueries = []
                for line in generated.splitlines():
                    clean = line.strip().lstrip("-*0123456789.、 ")
                    if clean and clean not in subqueries:
                        subqueries.append(clean)
                subqueries = subqueries[: config.MAX_SUBQUERIES]
                if not subqueries:
                    subqueries = [query]
                documents = []
                for subquery in subqueries:
                    documents.extend(self._retrieve(subquery, category))
                documents = self._deduplicate(documents)
            elif strategy == STRATEGY_BACKTRACKING:
                simplified = self.llm.complete(
                    backtracking_prompt(query),
                    system=SYSTEM_PROMPT,
                )
                documents = self._retrieve(simplified or query, category)
            else:
                documents = self._retrieve(query, category)
            documents = documents[: config.CANDIDATE_M]
            positive_scores = [
                float(doc.metadata.get("score"))
                for doc in documents
                if doc.metadata.get("score") is not None
            ]
            if positive_scores:
                top_score = max(positive_scores)
                if top_score > 0:
                    relative_floor = top_score * 0.25
                    documents = [
                        doc
                        for doc in documents
                        if doc.metadata.get("score") is None
                        or float(doc.metadata.get("score")) >= relative_floor
                    ]
            return documents
        except Exception as exc:
            logger.exception("After-sales retrieval failed: %s", exc)
            return []

    @staticmethod
    def documents_to_citations(documents: list[Any]) -> list[Citation]:
        citations = []
        for doc in documents:
            metadata = doc.metadata or {}
            citations.append(
                Citation(
                    doc_id=str(
                        metadata.get("doc_id")
                        or metadata.get("source")
                        or "unknown"
                    ),
                    title=str(metadata.get("doc_title") or metadata.get("source_name") or "未知文档"),
                    section=metadata.get("section_title") or None,
                    category=str(metadata.get("category") or metadata.get("source") or "general"),
                    version=metadata.get("version"),
                    page_no=int(metadata.get("page_no") or 0) or None,
                    score=(
                        float(metadata["score"])
                        if metadata.get("score") is not None
                        else None
                    ),
                    content=doc.page_content,
                )
            )
        return citations

    @staticmethod
    def build_context(citations: list[Citation]) -> str:
        blocks = []
        for index, citation in enumerate(citations, start=1):
            blocks.append(
                f"[{index}] {citation.title} / {citation.section or '未标注章节'}\n"
                f"{citation.content or ''}"
            )
        return "\n\n".join(blocks)

    def generate_answer(
        self,
        *,
        query: str,
        history: list[dict[str, Any]],
        order_facts: dict[str, Any] | None,
        citations: list[Citation],
    ) -> Iterator[str]:
        citation_dicts = [
            item.model_dump(exclude={"content"}) for item in citations
        ]
        prompt = answer_prompt(
            query=query,
            history=history,
            order_facts=order_facts,
            context=self.build_context(citations),
            citations=citation_dicts,
        )
        try:
            yield from self.llm.stream(prompt, system=SYSTEM_PROMPT)
        except Exception as exc:
            logger.exception("Answer generation failed: %s", exc)
            yield "抱歉，售后知识服务暂时不可用，请联系人工客服处理。"

    def generate_general(
        self,
        *,
        query: str,
        history: list[dict[str, Any]],
    ) -> Iterator[str]:
        prompt = general_prompt(query, history)
        try:
            yield from self.llm.stream(prompt, system=SYSTEM_PROMPT)
        except Exception as exc:
            logger.exception("General answer generation failed: %s", exc)
            yield "抱歉，智能客服暂时不可用，请稍后重试。"
