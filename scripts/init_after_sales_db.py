"""Create and seed the after-sales MySQL tables.

Run from the project root:
    python scripts/init_after_sales_db.py
"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import pymysql


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from base.config import Config  # noqa: E402


TABLE_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS after_sales_faq (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        category VARCHAR(50) NOT NULL,
        question VARCHAR(1000) NOT NULL,
        answer TEXT NOT NULL,
        keywords VARCHAR(500) NULL,
        knowledge_version VARCHAR(30) NOT NULL DEFAULT 'v1',
        enabled TINYINT NOT NULL DEFAULT 1,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY uk_category_question (category, question(700)),
        KEY idx_category_enabled (category, enabled)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS orders (
        order_no VARCHAR(32) PRIMARY KEY,
        user_id VARCHAR(36) NOT NULL,
        product_name VARCHAR(200) NOT NULL,
        order_status VARCHAR(30) NOT NULL,
        payment_status VARCHAR(30) NOT NULL,
        logistics_company VARCHAR(100) NULL,
        tracking_no VARCHAR(100) NULL,
        shipped_at DATETIME NULL,
        delivered_at DATETIME NULL,
        after_sales_deadline DATETIME NULL,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        KEY idx_user_id (user_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS conversations (
        id INT AUTO_INCREMENT PRIMARY KEY,
        session_id VARCHAR(36) NOT NULL,
        question TEXT NOT NULL,
        answer TEXT NOT NULL,
        timestamp DATETIME NOT NULL,
        intent VARCHAR(50) NULL,
        category VARCHAR(50) NULL,
        route VARCHAR(30) NULL,
        citations_json JSON NULL,
        need_human TINYINT NOT NULL DEFAULT 0,
        handoff_reason VARCHAR(500) NULL,
        INDEX idx_session_id (session_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS session_context (
        session_id VARCHAR(36) PRIMARY KEY,
        user_id VARCHAR(36) NULL,
        active_order_no VARCHAR(32) NULL,
        last_category VARCHAR(50) NULL,
        last_intent VARCHAR(50) NULL,
        last_citations_json JSON NULL,
        expires_at DATETIME NOT NULL,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS handoff_tickets (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        session_id VARCHAR(36) NOT NULL,
        user_id VARCHAR(36) NULL,
        question TEXT NOT NULL,
        reason VARCHAR(200) NOT NULL,
        route VARCHAR(30) NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        KEY idx_session_id (session_id),
        KEY idx_status_created (status, created_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
)


def ensure_conversation_columns(cursor) -> None:
    columns = {
        "intent": "VARCHAR(50) NULL",
        "category": "VARCHAR(50) NULL",
        "route": "VARCHAR(30) NULL",
        "citations_json": "JSON NULL",
        "need_human": "TINYINT NOT NULL DEFAULT 0",
        "handoff_reason": "VARCHAR(500) NULL",
    }
    for name, definition in columns.items():
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.columns
            WHERE table_schema = DATABASE()
              AND table_name = 'conversations'
              AND column_name = %s
            """,
            (name,),
        )
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                f"ALTER TABLE conversations ADD COLUMN {name} {definition}"
            )


def seed_faq(cursor) -> int:
    path = PROJECT_ROOT / "data" / "after_sales" / "faq.csv"
    count = 0
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            cursor.execute(
                """
                INSERT INTO after_sales_faq (
                    category, question, answer, keywords,
                    knowledge_version, enabled
                ) VALUES (%s, %s, %s, %s, %s, 1)
                ON DUPLICATE KEY UPDATE
                    answer = VALUES(answer),
                    keywords = VALUES(keywords),
                    knowledge_version = VALUES(knowledge_version),
                    enabled = 1,
                    updated_at = NOW()
                """,
                (
                    row["category"],
                    row["question"],
                    row["answer"],
                    row["keywords"],
                    row["knowledge_version"],
                ),
            )
            count += 1
    return count


def seed_orders(cursor) -> int:
    path = PROJECT_ROOT / "data" / "after_sales" / "orders.csv"
    count = 0
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            values = [
                row["order_no"],
                row["user_id"],
                row["product_name"],
                row["order_status"],
                row["payment_status"],
                row["logistics_company"] or None,
                row["tracking_no"] or None,
                row["shipped_at"] or None,
                row["delivered_at"] or None,
                row["after_sales_deadline"] or None,
            ]
            cursor.execute(
                """
                INSERT INTO orders (
                    order_no, user_id, product_name, order_status,
                    payment_status, logistics_company, tracking_no,
                    shipped_at, delivered_at, after_sales_deadline
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    user_id = VALUES(user_id),
                    product_name = VALUES(product_name),
                    order_status = VALUES(order_status),
                    payment_status = VALUES(payment_status),
                    logistics_company = VALUES(logistics_company),
                    tracking_no = VALUES(tracking_no),
                    shipped_at = VALUES(shipped_at),
                    delivered_at = VALUES(delivered_at),
                    after_sales_deadline = VALUES(after_sales_deadline),
                    updated_at = NOW()
                """,
                values,
            )
            count += 1
    return count


def main() -> None:
    conf = Config()
    connection = pymysql.connect(
        host=conf.MYSQL_HOST,
        user=conf.MYSQL_USER,
        password=conf.MYSQL_PASSWORD,
        database=conf.MYSQL_DATABASE,
        charset="utf8mb4",
        autocommit=False,
    )
    try:
        with connection.cursor() as cursor:
            for statement in TABLE_STATEMENTS:
                cursor.execute(statement)
            ensure_conversation_columns(cursor)
            faq_count = seed_faq(cursor)
            order_count = seed_orders(cursor)
        connection.commit()
        print(f"after-sales tables ready: FAQ={faq_count}, orders={order_count}")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
