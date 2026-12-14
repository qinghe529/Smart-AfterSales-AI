"""Mock order lookup with explicit access checks and slot resolution."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from base.logger import logger

from .schemas import OrderFact, OrderResolution, SessionContext


class OrderNotFoundError(LookupError):
    pass


class OrderAccessDeniedError(PermissionError):
    pass


class OrderService:
    def __init__(self, mysql_client: Any, order_pattern: str = r"\bSA\d{11}\b"):
        self.mysql_client = mysql_client
        self.order_pattern = re.compile(order_pattern, re.IGNORECASE)

    def extract_order_numbers(self, query: str) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for match in self.order_pattern.finditer(query or ""):
            value = match.group(0).upper()
            if value not in seen:
                seen.add(value)
                result.append(value)
        return result

    @staticmethod
    def mask_order_no(order_no: str | None) -> str | None:
        if not order_no:
            return None
        if len(order_no) <= 6:
            return "***"
        return f"{order_no[:2]}******{order_no[-4:]}"

    @staticmethod
    def _days_ago(value: datetime | None, now: datetime | None = None) -> int | None:
        if not value:
            return None
        now = now or datetime.now()
        return max(0, (now - value).days)

    def get_order(self, order_no: str, user_id: str) -> OrderFact:
        cursor = self.mysql_client.cursor
        cursor.execute(
            """
            SELECT order_no, user_id, product_name, order_status, payment_status,
                   logistics_company, tracking_no, shipped_at, delivered_at,
                   after_sales_deadline
            FROM orders
            WHERE order_no = %s
            """,
            (order_no,),
        )
        row = cursor.fetchone()
        if not row:
            raise OrderNotFoundError(f"Order not found: {self.mask_order_no(order_no)}")
        if str(row[1]) != str(user_id):
            raise OrderAccessDeniedError(
                f"Order access denied: {self.mask_order_no(order_no)}"
            )

        now = datetime.now()
        fact = OrderFact(
            order_no=row[0],
            user_id=str(row[1]),
            product_name=row[2],
            order_status=row[3],
            payment_status=row[4],
            logistics_company=row[5],
            tracking_no=row[6],
            shipped_at=row[7],
            delivered_at=row[8],
            after_sales_deadline=row[9],
            delivered_days_ago=self._days_ago(row[8], now),
            days_since_shipped=self._days_ago(row[7], now),
        )
        logger.info("Order lookup succeeded: %s", self.mask_order_no(order_no))
        return fact

    def resolve(
        self,
        query: str,
        user_id: str,
        session_context: SessionContext,
        needs_order: bool = False,
    ) -> OrderResolution:
        candidates = self.extract_order_numbers(query)
        if len(candidates) > 1:
            return OrderResolution(
                status="ambiguous",
                reason="一张消息中出现了多个订单号，请选择要查询的订单",
                candidates=[
                    self.mask_order_no(item) or item for item in candidates
                ],
            )

        order_no = candidates[0] if candidates else session_context.active_order_no
        if not order_no:
            status = "missing" if needs_order else "absent"
            reason = "订单类问题需要订单号，请提供订单号" if needs_order else None
            return OrderResolution(status=status, reason=reason)

        try:
            fact = self.get_order(order_no, user_id)
        except OrderNotFoundError:
            return OrderResolution(
                status="not_found",
                reason="订单不存在或无法验证",
                order_no_masked=self.mask_order_no(order_no),
            )
        except OrderAccessDeniedError:
            return OrderResolution(
                status="access_denied",
                reason="当前用户无权访问该订单",
                order_no_masked=self.mask_order_no(order_no),
            )

        return OrderResolution(
            status="found",
            order_no=order_no,
            order_no_masked=self.mask_order_no(order_no),
            fact=fact,
        )
