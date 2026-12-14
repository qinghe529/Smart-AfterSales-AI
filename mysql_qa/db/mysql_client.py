"""Minimal MySQL connection shared by the after-sales services."""

from __future__ import annotations

import pymysql

from base.config import Config
from base.logger import logger


class MySQLClient:
    def __init__(self):
        self.logger = logger
        try:
            self.connection = pymysql.connect(
                host=Config().MYSQL_HOST,
                user=Config().MYSQL_USER,
                password=Config().MYSQL_PASSWORD,
                database=Config().MYSQL_DATABASE,
                charset="utf8mb4",
                autocommit=False,
            )
            self.cursor = self.connection.cursor()
            self.logger.info("MySQL 连接成功")
        except pymysql.MySQLError as exc:
            self.logger.error("MySQL 连接失败: %s", exc)
            raise

    def close(self):
        try:
            self.connection.close()
            self.logger.info("MySQL 连接已关闭")
        except pymysql.MySQLError as exc:
            self.logger.error("关闭 MySQL 连接失败: %s", exc)
