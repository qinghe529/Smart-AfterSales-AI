"""Version-aware FAQ lookup with Redis cache and BM25 fallback."""

from __future__ import annotations

import hashlib
import json
import re
from difflib import SequenceMatcher
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from base.logger import logger
from mysql_qa.utils.preprocess import preprocess_text

from .schemas import FAQHit


class AfterSalesFAQService:
    def __init__(
        self,
        mysql_client: Any,
        redis_client: Any,
        *,
        knowledge_version: str = "v1",
        threshold: float = 0.80,
        ttl_seconds: int = 86400,
    ):
        self.mysql_client = mysql_client
        self.redis_client = redis_client
        self.knowledge_version = knowledge_version
        self.threshold = float(threshold)
        self.ttl_seconds = max(60, int(ttl_seconds))
        self._models: dict[str, tuple[list[dict[str, Any]], BM25Okapi]] = {}

    def _corpus_key(self, category: str | None) -> str:
        return f"faq:corpus:{self.knowledge_version}:{category or 'all'}"

    def _answer_key(self, query: str, category: str | None) -> str:
        digest = hashlib.sha1(query.encode("utf-8")).hexdigest()
        return (
            f"faq:answer:{self.knowledge_version}:"
            f"{category or 'all'}:{digest}"
        )

    def _load_from_mysql(self, category: str | None) -> list[dict[str, Any]]:
        cursor = self.mysql_client.cursor
        if category:
            cursor.execute(
                """
                SELECT category, question, answer, knowledge_version
                FROM after_sales_faq
                WHERE enabled = 1
                  AND knowledge_version = %s
                  AND category = %s
                ORDER BY id
                """,
                (self.knowledge_version, category),
            )
        else:
            cursor.execute(
                """
                SELECT category, question, answer, knowledge_version
                FROM after_sales_faq
                WHERE enabled = 1
                  AND knowledge_version = %s
                ORDER BY id
                """,
                (self.knowledge_version,),
            )
        return [
            {
                "category": row[0],
                "question": row[1],
                "answer": row[2],
                "knowledge_version": row[3],
            }
            for row in cursor.fetchall()
        ]

    def _load_corpus(self, category: str | None) -> list[dict[str, Any]]:
        key = self._corpus_key(category)
        try:
            cached = self.redis_client.get_data(key)
        except Exception as exc:
            logger.warning("FAQ corpus cache read failed: %s", exc)
            cached = None
        if cached:
            return cached

        records = self._load_from_mysql(category)
        try:
            self.redis_client.client.setex(
                key,
                self.ttl_seconds,
                json.dumps(records, ensure_ascii=False),
            )
        except Exception as exc:
            logger.warning("FAQ corpus cache write failed: %s", exc)
        return records

    def _get_model(
        self,
        category: str | None,
    ) -> tuple[list[dict[str, Any]], BM25Okapi] | None:
        key = category or "all"
        if key in self._models:
            return self._models[key]

        records = self._load_corpus(category)
        if not records:
            return None
        tokenized = [preprocess_text(item["question"]) for item in records]
        model = (records, BM25Okapi(tokenized))
        self._models[key] = model
        return model

    @staticmethod
    def _softmax(scores: np.ndarray) -> np.ndarray:
        if scores.size == 0:
            return scores
        exp_scores = np.exp(scores - np.max(scores))
        total = np.sum(exp_scores)
        if total == 0:
            return np.zeros_like(scores)
        return exp_scores / total

    @staticmethod
    def _normalize_text(text: str) -> str:
        return re.sub(r"[\W_]+", "", (text or "").lower())

    def _relevance_score(
        self,
        query: str,
        question: str,
        raw_score: float,
        max_raw: float,
    ) -> float:
        query_tokens = set(preprocess_text(query))
        question_tokens = set(preprocess_text(question))
        coverage = (
            len(query_tokens & question_tokens) / max(1, len(query_tokens))
            if query_tokens
            else 0.0
        )
        sequence = SequenceMatcher(
            None,
            self._normalize_text(query),
            self._normalize_text(question),
        ).ratio()
        bm25_relative = raw_score / max_raw if max_raw > 0 else 0.0
        return 0.55 * sequence + 0.35 * coverage + 0.10 * bm25_relative

    def search(
        self,
        query: str,
        category: str | None = None,
        threshold: float | None = None,
    ) -> FAQHit | None:
        if not query or not query.strip():
            return None

        cache_key = self._answer_key(query, category)
        try:
            cached = self.redis_client.client.get(cache_key)
            if cached:
                return FAQHit(**json.loads(cached))
        except Exception as exc:
            logger.warning("FAQ answer cache read failed: %s", exc)

        model = self._get_model(category)
        if not model:
            return None
        records, bm25 = model
        tokens = preprocess_text(query)
        if not tokens:
            return None

        raw_scores = [float(value) for value in bm25.get_scores(tokens)]
        max_raw = max(raw_scores) if raw_scores else 0.0
        relevance_scores = [
            self._relevance_score(
                query,
                record["question"],
                raw_scores[index],
                max_raw,
            )
            for index, record in enumerate(records)
        ]
        best_idx = max(
            range(len(relevance_scores)),
            key=relevance_scores.__getitem__,
        )
        best_score = float(relevance_scores[best_idx])
        effective_threshold = (
            self.threshold if threshold is None else float(threshold)
        )
        if best_score < effective_threshold:
            logger.info(
                "FAQ miss: query=%r category=%s score=%.4f threshold=%.4f",
                query,
                category or "all",
                best_score,
                effective_threshold,
            )
            return None

        record = records[best_idx]
        hit = FAQHit(
            question=record["question"],
            answer=record["answer"],
            score=best_score,
            category=record["category"],
            knowledge_version=record["knowledge_version"],
        )
        try:
            self.redis_client.client.setex(
                cache_key,
                self.ttl_seconds,
                hit.model_dump_json(),
            )
        except Exception as exc:
            logger.warning("FAQ answer cache write failed: %s", exc)
        return hit

    def clear_cache(self, category: str | None = None) -> None:
        self._models.pop(category or "all", None)
        try:
            self.redis_client.client.delete(self._corpus_key(category))
        except Exception as exc:
            logger.warning("FAQ corpus cache clear failed: %s", exc)
