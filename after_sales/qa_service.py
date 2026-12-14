"""Main after-sales orchestration used by the FastAPI application."""

from __future__ import annotations

import json
import re
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Callable

import pymysql

from base.config import config
from base.logger import logger
from mysql_qa import MySQLClient, RedisClient

from .constants import (
    ROUTE_CLARIFY,
    ROUTE_FAQ,
    ROUTE_GENERAL,
    ROUTE_GREETING,
    ROUTE_HANDOFF,
    ROUTE_ORDER_RAG,
    ROUTE_RAG,
)
from .evidence_gate import EvidenceGate
from .faq_service import AfterSalesFAQService
from .handoff_service import HandoffService
from .llm_client import DashScopeClient
from .order_service import OrderService
from .rag_service import AfterSalesRAGService
from .routing_service import RoutingService
from .schemas import (
    AnswerResult,
    Citation,
    FAQHit,
    OrderResolution,
    SessionContext,
)
from .session_service import SessionService


GREETING_RESPONSES = (
    (re.compile(r"^(你好|您好|hi|hello)", re.I), "你好，我是 Smart AfterSales AI，有什么售后问题可以帮您？"),
    (re.compile(r"^(你是谁|你叫什么|你能做什么)", re.I), "我是智能售后客服，可以查询售后政策、物流状态并协助转人工。"),
    (re.compile(r"^(谢谢|好的|明白了)", re.I), "不客气，如需继续查询售后问题可以随时告诉我。"),
)


@dataclass
class QueryPlan:
    context: SessionContext
    route: str
    category: str
    intent: str
    need_human: bool = False
    handoff_reason: str | None = None
    clarification: str | None = None
    faq_hit: FAQHit | None = None
    order_resolution: OrderResolution | None = None
    retrieval_query: str | None = None
    answer: str | None = None


class AfterSalesQASystem:
    def __init__(
        self,
        *,
        mysql_client: Any | None = None,
        redis_client: Any | None = None,
        vector_store: Any | None = None,
        llm: Any | None = None,
        rag_service: Any | None = None,
        user_id: str = "demo-user",
    ):
        self.user_id = user_id
        self.mysql_client = mysql_client or MySQLClient()
        self.redis_client = redis_client or RedisClient()
        self.vector_store = vector_store
        self.llm = llm
        self.rag_service = rag_service
        self.faq_service = AfterSalesFAQService(
            self.mysql_client,
            self.redis_client,
            knowledge_version=config.FAQ_KNOWLEDGE_VERSION,
            threshold=config.FAQ_THRESHOLD,
        )
        self.session_service = SessionService(
            self.mysql_client,
            ttl_seconds=config.SESSION_CONTEXT_TTL_SECONDS,
        )
        self.order_service = OrderService(
            self.mysql_client,
            order_pattern=config.ORDER_NO_PATTERN,
        )
        self.handoff_service = HandoffService()
        self.routing_service = RoutingService(
            self.handoff_service,
            self.order_service,
        )
        self.evidence_gate = EvidenceGate(
            min_candidate_count=config.EVIDENCE_MIN_CANDIDATE_COUNT,
            rerank_min_score=config.EVIDENCE_RERANK_MIN_SCORE,
            require_current_version=config.EVIDENCE_REQUIRE_CURRENT_VERSION,
        )

    def _ensure_rag_service(self) -> AfterSalesRAGService:
        if self.rag_service is not None:
            return self.rag_service
        if self.rag_service is None:
            if self.vector_store is None:
                from rag_qa.core.vector_store import VectorStore

                self.vector_store = VectorStore()
            if self.llm is None:
                self.llm = DashScopeClient()
            self.rag_service = AfterSalesRAGService(self.vector_store, self.llm)
        return self.rag_service

    @staticmethod
    def _greeting_answer(query: str) -> str | None:
        text = (query or "").strip()
        for pattern, answer in GREETING_RESPONSES:
            if pattern.search(text):
                return answer
        return None

    @staticmethod
    def _intent_for(category: str, query: str) -> str:
        if "质量问题" in query and ("退货" in query or "退" in query):
            return "quality_return"
        if "运费" in query:
            return "return_freight"
        if "订单" in query or "到哪" in query or "签收" in query:
            return "order_status"
        return {
            "return_refund": "return_policy",
            "logistics": "logistics_policy",
            "warranty": "warranty_policy",
            "product_usage": "product_usage",
            "invoice": "invoice_policy",
        }.get(category, "general_question")

    @staticmethod
    def _expand_follow_up(
        query: str,
        context: SessionContext,
    ) -> str:
        text = (query or "").strip()
        is_follow_up = any(
            marker in text
            for marker in ("那", "这个", "这种", "它", "还")
        )
        if not is_follow_up:
            return text
        if "运费" in text:
            return "质量问题退货 退货运费由谁承担"
        if "什么时候到" in text or "多久到" in text:
            return "订单 物流运输时效 预计到达时间 不能编造具体到达日期"
        prefix = " ".join(
            item
            for item in (context.last_category, context.last_intent)
            if item
        )
        return f"{prefix} {text}".strip()

    def _fetch_recent_history(self, session_id: str) -> list[dict[str, str]]:
        try:
            self.mysql_client.cursor.execute(
                """
                SELECT question, answer
                FROM conversations
                WHERE session_id = %s
                ORDER BY timestamp DESC
                LIMIT 5
                """,
                (session_id,),
            )
            rows = self.mysql_client.cursor.fetchall()
            return [
                {"question": row[0], "answer": row[1]}
                for row in reversed(rows)
            ]
        except pymysql.MySQLError as exc:
            logger.warning("Fetch conversation history failed: %s", exc)
            return []

    def get_session_history(self, session_id: str) -> list[dict[str, str]]:
        return self._fetch_recent_history(session_id)

    def _save_turn(
        self,
        *,
        session_id: str,
        question: str,
        answer: str,
        intent: str,
        category: str,
        route: str,
        citations: list[Citation],
        need_human: bool,
        handoff_reason: str | None,
    ) -> None:
        citation_json = json.dumps(
            [item.model_dump(exclude={"content"}) for item in citations],
            ensure_ascii=False,
        )
        try:
            self.mysql_client.cursor.execute(
                """
                INSERT INTO conversations (
                    session_id, question, answer, timestamp, intent,
                    category, route, citations_json, need_human, handoff_reason
                ) VALUES (%s, %s, %s, NOW(), %s, %s, %s, %s, %s, %s)
                """,
                (
                    session_id,
                    question,
                    answer,
                    intent,
                    category,
                    route,
                    citation_json,
                    1 if need_human else 0,
                    handoff_reason,
                ),
            )
            self.mysql_client.connection.commit()
        except pymysql.MySQLError as exc:
            logger.warning("Extended conversation insert failed: %s", exc)
            try:
                self.mysql_client.connection.rollback()
                self.mysql_client.cursor.execute(
                    """
                    INSERT INTO conversations (session_id, question, answer, timestamp)
                    VALUES (%s, %s, %s, NOW())
                    """,
                    (session_id, question, answer),
                )
                self.mysql_client.connection.commit()
            except pymysql.MySQLError as fallback_exc:
                logger.error("Conversation insert failed: %s", fallback_exc)

    def _update_context_after_turn(
        self,
        plan: QueryPlan,
        citations: list[Citation],
    ) -> None:
        active_order = (
            plan.order_resolution.order_no
            if plan.order_resolution and plan.order_resolution.status == "found"
            else None
        )
        try:
            self.session_service.update_context(
                plan.context,
                active_order_no=active_order,
                last_category=plan.category,
                last_intent=plan.intent,
                citations=[
                    item.model_dump(exclude={"content"}) for item in citations
                ],
            )
        except Exception as exc:
            logger.warning("Session context update failed: %s", exc)

    def _save_handoff_ticket(
        self,
        *,
        session_id: str,
        question: str,
        reason: str | None,
        route: str,
    ) -> None:
        if not reason:
            return
        try:
            self.mysql_client.cursor.execute(
                """
                INSERT INTO handoff_tickets (
                    session_id, user_id, question, reason, route, status
                ) VALUES (%s, %s, %s, %s, %s, 'pending')
                """,
                (session_id, self.user_id, question, reason[:200], route),
            )
            self.mysql_client.connection.commit()
        except pymysql.MySQLError as exc:
            logger.warning("Handoff ticket insert failed: %s", exc)
            self.mysql_client.connection.rollback()

    def prepare(self, query: str, session_id: str, category: str | None = None) -> QueryPlan:
        context = self.session_service.get_context(session_id, self.user_id)
        handoff_reason = self.handoff_service.precheck(query)
        inferred_category = self.routing_service.infer_category(
            query,
            category,
            context,
        )
        intent = self._intent_for(inferred_category, query)

        if handoff_reason:
            return QueryPlan(
                context=context,
                route=ROUTE_HANDOFF,
                category=inferred_category,
                intent=intent,
                need_human=True,
                handoff_reason=handoff_reason,
                answer=(
                    "这个问题需要人工客服进一步处理。"
                    "我已记录您的诉求，请通过人工客服入口继续沟通。"
                ),
            )

        greeting = self._greeting_answer(query)
        if greeting:
            return QueryPlan(
                context=context,
                route=ROUTE_GREETING,
                category=inferred_category,
                intent="greeting",
                answer=greeting,
            )

        faq_hit = self.faq_service.search(query, inferred_category)
        if faq_hit:
            return QueryPlan(
                context=context,
                route=ROUTE_FAQ,
                category=faq_hit.category,
                intent=intent,
                faq_hit=faq_hit,
                answer=faq_hit.answer,
            )

        needs_order = self.routing_service.needs_order_facts(
            query,
            inferred_category,
            context,
        )
        order_resolution = None
        if needs_order:
            order_resolution = self.order_service.resolve(
                query,
                self.user_id,
                context,
                needs_order=True,
            )
            if order_resolution.status == "ambiguous":
                return QueryPlan(
                    context=context,
                    route=ROUTE_CLARIFY,
                    category=inferred_category,
                    intent=intent,
                    order_resolution=order_resolution,
                    clarification=order_resolution.reason,
                    answer=order_resolution.reason,
                )
            if order_resolution.status == "missing":
                return QueryPlan(
                    context=context,
                    route=ROUTE_CLARIFY,
                    category=inferred_category,
                    intent=intent,
                    order_resolution=order_resolution,
                    clarification=order_resolution.reason,
                    answer=order_resolution.reason,
                )
            if order_resolution.status in {"not_found", "access_denied"}:
                return QueryPlan(
                    context=context,
                    route=ROUTE_HANDOFF,
                    category=inferred_category,
                    intent=intent,
                    order_resolution=order_resolution,
                    need_human=True,
                    handoff_reason=order_resolution.reason,
                    answer="暂时无法验证该订单，请转人工客服处理。",
                )

        if inferred_category == "general" and not needs_order:
            return QueryPlan(
                context=context,
                route=ROUTE_GENERAL,
                category="general",
                intent="general_question",
            )

        route = ROUTE_ORDER_RAG if order_resolution and order_resolution.fact else ROUTE_RAG
        return QueryPlan(
            context=context,
            route=route,
            category=inferred_category,
            intent=intent,
            order_resolution=order_resolution,
            retrieval_query=self._expand_follow_up(query, context),
        )

    def quick_answer(
        self,
        query: str,
        session_id: str,
        category: str | None = None,
    ) -> tuple[AnswerResult | None, str]:
        start = time.time()
        plan = self.prepare(query, session_id, category)
        if plan.route not in {
            ROUTE_GREETING,
            ROUTE_FAQ,
            ROUTE_HANDOFF,
            ROUTE_CLARIFY,
        }:
            return None, plan.route

        answer = plan.answer or ""
        result = AnswerResult(
            answer=answer,
            session_id=session_id,
            route=plan.route,
            intent=plan.intent,
            category=plan.category,
            need_human=plan.need_human,
            handoff_reason=plan.handoff_reason,
            clarification=plan.clarification,
            processing_time=time.time() - start,
        )
        self._save_turn(
            session_id=session_id,
            question=query,
            answer=answer,
            intent=result.intent,
            category=result.category,
            route=result.route,
            citations=[],
            need_human=result.need_human,
            handoff_reason=result.handoff_reason,
        )
        if result.need_human:
            self._save_handoff_ticket(
                session_id=session_id,
                question=query,
                reason=result.handoff_reason,
                route=result.route,
            )
        self._update_context_after_turn(plan, [])
        return result, plan.route

    @staticmethod
    def _unsafe_commitment(answer: str) -> bool:
        risky = re.compile(r"(保证|一定|绝对).{0,12}(退款|到账|赔偿|换新|退货)", re.I)
        negated = re.compile(r"(不得|不能|无法|不可|不会).{0,12}(退款|到账|赔偿|换新|退货)", re.I)
        for sentence in re.split(r"[。！？\n]", answer):
            if risky.search(sentence) and not negated.search(sentence):
                return True
        return False

    def stream_query(
        self,
        query: str,
        session_id: str | None = None,
        category: str | None = None,
    ) -> Iterator[dict[str, Any]]:
        session_id = session_id or str(uuid.uuid4())
        start = time.time()
        yield {"type": "start", "session_id": session_id}

        try:
            plan = self.prepare(query, session_id, category)
            citations: list[Citation] = []
            full_answer = ""

            if plan.route in {
                ROUTE_GREETING,
                ROUTE_FAQ,
                ROUTE_HANDOFF,
                ROUTE_CLARIFY,
            }:
                full_answer = plan.answer or ""
                if full_answer:
                    yield {
                        "type": "token",
                        "token": full_answer,
                        "session_id": session_id,
                    }
            else:
                rag = self._ensure_rag_service()
                history = self._fetch_recent_history(session_id)
                if plan.route == ROUTE_GENERAL:
                    for token in rag.generate_general(query=query, history=history):
                        full_answer += token
                        yield {
                            "type": "token",
                            "token": token,
                            "session_id": session_id,
                        }
                else:
                    retrieval_query = plan.retrieval_query or query
                    strategy = rag.select_strategy(retrieval_query)
                    documents = rag.retrieve(
                        retrieval_query,
                        plan.category,
                        strategy,
                    )
                    citations = rag.documents_to_citations(documents)
                    order_facts = (
                        plan.order_resolution.fact.model_dump()
                        if plan.order_resolution and plan.order_resolution.fact
                        else None
                    )
                    decision = self.evidence_gate.evaluate(
                        category=plan.category,
                        evidence=citations,
                        order_facts=order_facts,
                        required_slots={"order_no"} if order_facts else set(),
                    )
                    if not decision.passed:
                        plan.need_human = decision.action == "handoff"
                        plan.handoff_reason = decision.reason
                        full_answer = (
                            "目前没有找到足够可靠的售后依据，"
                            "请转人工客服进一步核实。"
                            if plan.need_human
                            else "请补充更具体的信息后再试。"
                        )
                        yield {
                            "type": "token",
                            "token": full_answer,
                            "session_id": session_id,
                        }
                    else:
                        for token in rag.generate_answer(
                            query=query,
                            history=history,
                            order_facts=order_facts,
                            citations=citations,
                        ):
                            full_answer += token
                            yield {
                                "type": "token",
                                "token": token,
                                "session_id": session_id,
                            }
                        if self._unsafe_commitment(full_answer):
                            plan.need_human = True
                            plan.handoff_reason = (
                                "生成内容包含未经政策明确支持的承诺"
                            )

            processing_time = time.time() - start
            confidence = next(
                (
                    citation.score
                    for citation in citations
                    if citation.score is not None
                ),
                None,
            )
            self._save_turn(
                session_id=session_id,
                question=query,
                answer=full_answer,
                intent=plan.intent,
                category=plan.category,
                route=plan.route,
                citations=citations,
                need_human=plan.need_human,
                handoff_reason=plan.handoff_reason,
            )
            if plan.need_human:
                self._save_handoff_ticket(
                    session_id=session_id,
                    question=query,
                    reason=plan.handoff_reason,
                    route=plan.route,
                )
            self._update_context_after_turn(plan, citations)
            yield {
                "type": "end",
                "session_id": session_id,
                "is_complete": True,
                "route": plan.route,
                "intent": plan.intent,
                "category": plan.category,
                "citations": [
                    item.model_dump(exclude={"content"}) for item in citations
                ],
                "confidence": confidence,
                "need_human": plan.need_human,
                "handoff_reason": plan.handoff_reason,
                "clarification": plan.clarification,
                "processing_time": processing_time,
            }
        except Exception as exc:
            logger.exception("After-sales stream query failed")
            yield {
                "type": "error",
                "code": "AFTER_SALES_QUERY_FAILED",
                "error": f"售后问答处理失败: {exc}",
                "session_id": session_id,
            }

    def answer_once(
        self,
        query: str,
        session_id: str | None = None,
        category: str | None = None,
    ) -> AnswerResult:
        events = list(self.stream_query(query, session_id, category))
        answer = "".join(
            event.get("token", "")
            for event in events
            if event.get("type") == "token"
        )
        end = next(
            (event for event in events if event.get("type") == "end"),
            {},
        )
        return AnswerResult(
            answer=answer,
            session_id=end.get("session_id", session_id or str(uuid.uuid4())),
            route=end.get("route", ROUTE_HANDOFF),
            intent=end.get("intent", "unknown"),
            category=end.get("category", "general"),
            citations=end.get("citations", []),
            confidence=end.get("confidence"),
            need_human=end.get("need_human", True),
            handoff_reason=end.get("handoff_reason"),
            clarification=end.get("clarification"),
            processing_time=end.get("processing_time", 0.0),
        )

    def clear_session_history(self, session_id: str) -> bool:
        try:
            self.mysql_client.cursor.execute(
                "DELETE FROM conversations WHERE session_id = %s",
                (session_id,),
            )
            self.mysql_client.connection.commit()
            try:
                self.session_service.clear_context(session_id)
            except Exception as exc:
                logger.warning("Session context clear failed: %s", exc)
            return True
        except pymysql.MySQLError as exc:
            logger.error("Clear conversation history failed: %s", exc)
            self.mysql_client.connection.rollback()
            return False
