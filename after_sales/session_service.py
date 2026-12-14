"""Persist business context separately from the short chat history."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

from base.logger import logger

from .schemas import SessionContext


class SessionService:
    def __init__(self, mysql_client: Any, ttl_seconds: int = 7200):
        self.mysql_client = mysql_client
        self.ttl_seconds = max(60, int(ttl_seconds))

    def get_context(self, session_id: str, user_id: str | None = None) -> SessionContext:
        cursor = self.mysql_client.cursor
        cursor.execute(
            """
            SELECT session_id, user_id, active_order_no, last_category,
                   last_intent, last_citations_json, expires_at, updated_at
            FROM session_context
            WHERE session_id = %s
            """,
            (session_id,),
        )
        row = cursor.fetchone()
        if not row or (row[6] and row[6] <= datetime.now()):
            return SessionContext(session_id=session_id, user_id=user_id)

        try:
            citations = json.loads(row[5]) if row[5] else []
        except (TypeError, ValueError):
            citations = []
        return SessionContext(
            session_id=row[0],
            user_id=row[1] or user_id,
            active_order_no=row[2],
            last_category=row[3],
            last_intent=row[4],
            last_citations=citations,
            expires_at=row[6],
            updated_at=row[7],
        )

    def update_context(
        self,
        context: SessionContext,
        *,
        active_order_no: str | None = None,
        last_category: str | None = None,
        last_intent: str | None = None,
        citations: list[dict[str, Any]] | None = None,
    ) -> SessionContext:
        now = datetime.now()
        if active_order_no is not None:
            context.active_order_no = active_order_no
        if last_category is not None:
            context.last_category = last_category
        if last_intent is not None:
            context.last_intent = last_intent
        if citations is not None:
            context.last_citations = citations
        context.updated_at = now
        context.expires_at = now + timedelta(seconds=self.ttl_seconds)

        self.mysql_client.cursor.execute(
            """
            INSERT INTO session_context (
                session_id, user_id, active_order_no, last_category,
                last_intent, last_citations_json, expires_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                user_id = VALUES(user_id),
                active_order_no = VALUES(active_order_no),
                last_category = VALUES(last_category),
                last_intent = VALUES(last_intent),
                last_citations_json = VALUES(last_citations_json),
                expires_at = VALUES(expires_at),
                updated_at = VALUES(updated_at)
            """,
            (
                context.session_id,
                context.user_id,
                context.active_order_no,
                context.last_category,
                context.last_intent,
                json.dumps(context.last_citations, ensure_ascii=False),
                context.expires_at,
                context.updated_at,
            ),
        )
        self.mysql_client.connection.commit()
        logger.info("Session context updated: %s", context.session_id)
        return context

    def clear_context(self, session_id: str) -> None:
        self.mysql_client.cursor.execute(
            "DELETE FROM session_context WHERE session_id = %s",
            (session_id,),
        )
        self.mysql_client.connection.commit()
