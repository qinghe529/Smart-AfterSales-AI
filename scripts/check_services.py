"""Read-only connectivity check for MySQL, Redis and Milvus."""

from __future__ import annotations

import sys
from pathlib import Path

import pymysql
import redis


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from base.config import Config  # noqa: E402


def main() -> None:
    conf = Config()

    mysql = pymysql.connect(
        host=conf.MYSQL_HOST,
        user=conf.MYSQL_USER,
        password=conf.MYSQL_PASSWORD,
        database=conf.MYSQL_DATABASE,
        charset="utf8mb4",
        connect_timeout=5,
    )
    try:
        with mysql.cursor() as cursor:
            cursor.execute("SELECT VERSION()")
            print(f"mysql=ok version={cursor.fetchone()[0]}")
    finally:
        mysql.close()

    redis_client = redis.StrictRedis(
        host=conf.REDIS_HOST,
        port=conf.REDIS_PORT,
        password=conf.REDIS_PASSWORD or None,
        db=conf.REDIS_DB,
        decode_responses=True,
        socket_connect_timeout=5,
    )
    print(f"redis=ok ping={redis_client.ping()}")

    try:
        from pymilvus import MilvusClient

        client = MilvusClient(
            uri=f"http://{conf.MILVUS_HOST}:{conf.MILVUS_PORT}",
            db_name=conf.MILVUS_DATABASE_NAME,
        )
        collections = client.list_collections()
        print(f"milvus=ok database={conf.MILVUS_DATABASE_NAME} collections={collections}")
    except Exception as exc:
        print(f"milvus=error {exc}")
        raise


if __name__ == "__main__":
    main()
