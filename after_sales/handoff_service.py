"""Deterministic rules that must run before LLM generation."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .constants import HANDOFF_REASONS


@dataclass(frozen=True)
class HandoffRule:
    reason: str
    pattern: re.Pattern[str]


class HandoffService:
    def __init__(self) -> None:
        self.rules = (
            HandoffRule(
                HANDOFF_REASONS["UNRESOLVED_CONFLICT"],
                re.compile(
                    r"到底哪个算数|客服.{0,12}又说|直播间.{0,20}(承诺|说)|必须.{0,8}准话",
                    re.I,
                ),
            ),
            HandoffRule(
                HANDOFF_REASONS["EXPLICIT_HUMAN"],
                re.compile(r"转人工|人工客服|真人客服|找客服|人工服务", re.I),
            ),
            HandoffRule(
                HANDOFF_REASONS["COMPLAINT_OR_LEGAL"],
                re.compile(
                    r"投诉|起诉|律师|法院|监管|曝光|12315|退一赔三", re.I
                ),
            ),
            HandoffRule(
                HANDOFF_REASONS["SAFETY_RISK"],
                re.compile(r"起火|爆炸|触电|冒烟|人身安全|受伤|漏电", re.I),
            ),
        )

    def precheck(self, query: str) -> str | None:
        text = (query or "").strip()
        for rule in self.rules:
            if rule.pattern.search(text):
                return rule.reason
        return None
