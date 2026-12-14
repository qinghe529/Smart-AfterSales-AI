from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta

from after_sales.constants import HANDOFF_REASONS
from after_sales.evidence_gate import EvidenceGate
from after_sales.faq_service import AfterSalesFAQService
from after_sales.handoff_service import HandoffService
from after_sales.order_service import OrderService
from after_sales.qa_service import AfterSalesQASystem
from after_sales.routing_service import RoutingService
from after_sales.schemas import Citation, SessionContext


class FakeRedisStore:
    def __init__(self):
        self.values = {}

    def get(self, key):
        return self.values.get(key)

    def setex(self, key, ttl, value):
        self.values[key] = value

    def delete(self, key):
        self.values.pop(key, None)


class FakeRedisClient:
    def __init__(self):
        self.client = FakeRedisStore()

    def get_data(self, key):
        value = self.client.get(key)
        return json.loads(value) if value else None


class FakeCursor:
    def __init__(self, rows_by_kind):
        self.rows_by_kind = rows_by_kind
        self.last_query = ""
        self.current_rows = []

    def execute(self, query, params=None):
        self.last_query = query
        if "FROM after_sales_faq" in query:
            self.current_rows = self.rows_by_kind["faq"]
        elif "FROM orders" in query:
            self.current_rows = self.rows_by_kind["orders"]
        elif "FROM session_context" in query:
            self.current_rows = self.rows_by_kind.get("session_context", [])
        elif "FROM conversations" in query:
            self.current_rows = self.rows_by_kind.get("conversations", [])
        else:
            self.current_rows = []

    def fetchall(self):
        return self.current_rows

    def fetchone(self):
        return self.current_rows[0] if self.current_rows else None


class FakeMySQLClient:
    def __init__(self, rows_by_kind):
        self.cursor = FakeCursor(rows_by_kind)
        self.connection = self

    def commit(self):
        return None

    def rollback(self):
        return None


class OrderServiceTests(unittest.TestCase):
    def setUp(self):
        delivered = datetime.now() - timedelta(days=3)
        self.mysql = FakeMySQLClient(
            {
                "orders": [
                    (
                        "SA20261105001",
                        "demo-user",
                        "蓝牙耳机",
                        "已签收",
                        "已支付",
                        "示例物流",
                        "SF100000001",
                        delivered,
                        delivered,
                        datetime.now() + timedelta(days=4),
                    )
                ],
                "faq": [],
            }
        )
        self.service = OrderService(self.mysql)

    def test_extract_and_mask_order_number(self):
        result = self.service.extract_order_numbers(
            "订单 SA20261105001 和 sa20261105002 到哪了"
        )
        self.assertEqual(result, ["SA20261105001", "SA20261105002"])
        self.assertEqual(
            self.service.mask_order_no("SA20261105001"),
            "SA******5001",
        )

    def test_resolve_active_order_from_session(self):
        context = SessionContext(
            session_id="s1",
            active_order_no="SA20261105001",
        )
        resolution = self.service.resolve("那什么时候能到？", "demo-user", context)
        self.assertEqual(resolution.status, "found")
        self.assertEqual(resolution.fact.product_name, "蓝牙耳机")

    def test_missing_order_requires_clarification(self):
        context = SessionContext(session_id="s2")
        resolution = self.service.resolve(
            "我的订单到哪了？",
            "demo-user",
            context,
            needs_order=True,
        )
        self.assertEqual(resolution.status, "missing")


class EvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = EvidenceGate(
            min_candidate_count=1,
            rerank_min_score=0.5,
            require_current_version=True,
        )

    def test_no_evidence_triggers_handoff(self):
        decision = self.gate.evaluate(category="return_refund", evidence=[])
        self.assertFalse(decision.passed)
        self.assertEqual(decision.reason, HANDOFF_REASONS["NO_EVIDENCE"])

    def test_conflicting_versions_trigger_handoff(self):
        evidence = [
            Citation(
                doc_id="return-policy",
                title="退货政策",
                category="return_refund",
                version="2025.1",
                score=0.9,
            ),
            Citation(
                doc_id="return-policy",
                title="退货政策",
                category="return_refund",
                version="2026.1",
                score=0.8,
            ),
        ]
        decision = self.gate.evaluate(
            category="return_refund",
            evidence=evidence,
        )
        self.assertFalse(decision.passed)
        self.assertEqual(
            decision.reason,
            HANDOFF_REASONS["POLICY_VERSION_CONFLICT"],
        )

    def test_matching_evidence_passes(self):
        decision = self.gate.evaluate(
            category="return_refund",
            evidence=[
                Citation(
                    doc_id="return-policy",
                    title="退货政策",
                    category="return_refund",
                    version="2026.1",
                    score=0.8,
                )
            ],
        )
        self.assertTrue(decision.passed)
        self.assertEqual(decision.confidence, 0.8)


class RoutingAndHandoffTests(unittest.TestCase):
    def setUp(self):
        rows = {
            "faq": [],
            "orders": [],
        }
        self.order_service = OrderService(FakeMySQLClient(rows))
        self.handoff = HandoffService()
        self.routing = RoutingService(self.handoff, self.order_service)

    def test_complaint_is_handoff(self):
        reason = self.handoff.precheck("我要投诉，还要起诉你们")
        self.assertEqual(reason, HANDOFF_REASONS["COMPLAINT_OR_LEGAL"])

    def test_category_follow_up_uses_session_context(self):
        category = self.routing.infer_category(
            "那运费谁出？",
            None,
            SessionContext(
                session_id="s1",
                last_category="return_refund",
            ),
        )
        self.assertEqual(category, "return_refund")

    def test_order_question_needs_order_slot(self):
        needs_order = self.routing.needs_order_facts(
            "我的订单到哪了？",
            "logistics",
            SessionContext(session_id="s1"),
        )
        self.assertTrue(needs_order)


class FAQServiceTests(unittest.TestCase):
    def test_exact_faq_hit(self):
        faq_rows = [
            (
                "return_refund",
                "商品没拆封可以七天无理由退货吗",
                "可以，商品完好即可申请。",
                "v1",
            ),
            (
                "logistics",
                "一般下单后多久发货",
                "通常48小时内发货。",
                "v1",
            ),
        ]
        mysql = FakeMySQLClient({"faq": faq_rows, "orders": []})
        redis = FakeRedisClient()
        service = AfterSalesFAQService(
            mysql,
            redis,
            knowledge_version="v1",
            threshold=0.5,
        )
        hit = service.search("商品没拆封可以七天无理由退货吗")
        self.assertIsNotNone(hit)
        self.assertEqual(hit.category, "return_refund")
        self.assertGreaterEqual(hit.score, 0.5)


class FakeRAGService:
    def generate_general(self, *, query, history):
        yield "这是一个通用问题的回答。"

    def select_strategy(self, query):
        return "direct"

    def retrieve(self, query, category, strategy):
        return []

    @staticmethod
    def documents_to_citations(documents):
        return []

    def generate_answer(self, **kwargs):
        yield "售后回答。"


class QAServiceTests(unittest.TestCase):
    def build_system(self, faq_rows=None, order_rows=None):
        mysql = FakeMySQLClient(
            {
                "faq": faq_rows or [],
                "orders": order_rows or [],
                "session_context": [],
                "conversations": [],
            }
        )
        redis = FakeRedisClient()
        return AfterSalesQASystem(
            mysql_client=mysql,
            redis_client=redis,
            rag_service=FakeRAGService(),
        )

    @staticmethod
    def collect_events(system, query, session_id="s1"):
        return list(system.stream_query(query, session_id=session_id))

    def test_faq_hit_ends_with_faq_route(self):
        system = self.build_system(
            faq_rows=[
                (
                    "return_refund",
                    "商品没拆封可以七天无理由退货吗",
                    "可以，商品完好即可申请。",
                    "v1",
                )
            ]
        )
        events = self.collect_events(
            system,
            "商品没拆封可以七天无理由退货吗",
        )
        self.assertEqual(events[0]["type"], "start")
        self.assertTrue(any(event["type"] == "token" for event in events))
        end = next(event for event in events if event["type"] == "end")
        self.assertEqual(end["route"], "faq")
        self.assertFalse(end["need_human"])

    def test_complaint_goes_to_handoff(self):
        system = self.build_system()
        events = self.collect_events(system, "我要投诉，还要起诉你们")
        end = next(event for event in events if event["type"] == "end")
        self.assertEqual(end["route"], "handoff")
        self.assertTrue(end["need_human"])

    def test_order_question_without_order_asks_clarification(self):
        system = self.build_system()
        events = self.collect_events(system, "我的订单到哪了？")
        end = next(event for event in events if event["type"] == "end")
        self.assertEqual(end["route"], "clarify")
        self.assertIn("订单号", end["clarification"])

    def test_general_question_uses_general_route(self):
        system = self.build_system()
        events = self.collect_events(system, "为什么天空是蓝色的")
        end = next(event for event in events if event["type"] == "end")
        self.assertEqual(end["route"], "general")


if __name__ == "__main__":
    unittest.main()
