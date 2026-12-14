"""Small wrapper around the DashScope OpenAI-compatible endpoint."""

from __future__ import annotations

from collections.abc import Iterator

from openai import OpenAI

from base.config import config


class DashScopeClient:
    def __init__(self):
        self.client = OpenAI(
            api_key=config.DASHSCOPE_API_KEY,
            base_url=config.DASHSCOPE_BASE_URL,
        )

    def complete(
        self,
        prompt: str,
        *,
        system: str = "你是一个可靠的中文业务助手。",
        temperature: float = 0.1,
        timeout: float = 30,
    ) -> str:
        completion = self.client.chat.completions.create(
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            timeout=timeout,
        )
        if not completion.choices:
            return ""
        return (completion.choices[0].message.content or "").strip()

    def stream(
        self,
        prompt: str,
        *,
        system: str = "你是一个可靠的中文业务助手。",
        temperature: float = 0.2,
        timeout: float = 30,
    ) -> Iterator[str]:
        completion = self.client.chat.completions.create(
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            timeout=timeout,
            stream=True,
        )
        for chunk in completion:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
