"""Business category, generic question and required-slot routing."""

from __future__ import annotations

import re

from .constants import VALID_CATEGORIES
from .handoff_service import HandoffService
from .order_service import OrderService
from .schemas import SessionContext


class RoutingService:
    CATEGORY_KEYWORDS = {
        "return_refund": (
            "退货",
            "退款",
            "换货",
            "退换",
            "无理由",
            "运费",
            "质量问题",
        ),
        "logistics": (
            "物流",
            "快递",
            "发货",
            "到货",
            "签收",
            "运输",
            "偏远地区",
        ),
        "warranty": (
            "保修",
            "维修",
            "换新",
            "故障",
            "检测",
            "人为损坏",
        ),
        "product_usage": (
            "怎么用",
            "设置",
            "连接",
            "说明书",
            "恢复出厂",
            "安装",
        ),
        "invoice": ("发票", "抬头", "税号", "开票"),
    }

    ORDER_INTENT_PATTERN = re.compile(
        r"订单|到哪|什么时候到|签收|退款进度|快递单号|运单号", re.I
    )
    GENERIC_PATTERN = re.compile(
        r"^(你是谁|你叫什么|你能做什么|谢谢|再见|好的|在吗)", re.I
    )

    def __init__(self, handoff_service: HandoffService, order_service: OrderService):
        self.handoff_service = handoff_service
        self.order_service = order_service

    def infer_category(
        self,
        query: str,
        explicit_category: str | None,
        context: SessionContext,
    ) -> str:
        if explicit_category in VALID_CATEGORIES:
            return explicit_category
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            if any(keyword in query for keyword in keywords):
                return category
        if context.last_category in VALID_CATEGORIES:
            return context.last_category
        return "general"

    def needs_order_facts(
        self,
        query: str,
        category: str,
        context: SessionContext,
    ) -> bool:
        if self.order_service.extract_order_numbers(query):
            return True
        if self.ORDER_INTENT_PATTERN.search(query):
            return True
        return bool(
            category == "logistics"
            and context.active_order_no
            and ("那" in query or "订单" in query)
        )

    def is_generic(self, query: str) -> bool:
        return bool(self.GENERIC_PATTERN.search((query or "").strip()))
