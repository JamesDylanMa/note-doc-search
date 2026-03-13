from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import date

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    doc_type: str = "unknown"
    confidence: float = 0.0
    keywords: list = field(default_factory=list)
    attributes: dict = field(default_factory=dict)


class LLMFallback:
    def __init__(
        self,
        model="claude-sonnet-4-20250514",
        daily_limit=10000,
        known_types=None,
    ):
        self.model = model
        self.daily_limit = daily_limit
        self.known_types = known_types or []
        self.daily_count = 0
        self._count_date = date.today()
        self._client = None

    def _increment_count(self):
        today = date.today()
        if today != self._count_date:
            self.daily_count = 0
            self._count_date = today
        self.daily_count += 1

    def is_over_limit(self):
        today = date.today()
        if today != self._count_date:
            return False
        return self.daily_count >= self.daily_limit

    def warn_ratio(self, total_processed):
        if total_processed == 0:
            return 0.0
        return self.daily_count / total_processed

    async def classify(self, text):
        if self.is_over_limit():
            logger.warning("LLM daily limit reached: %d", self.daily_limit)
            return LLMResult()

        client = self._get_client()
        prompt = self._build_classify_prompt(text[:3000])

        response = await client.messages.create(
            model=self.model,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )

        self._increment_count()
        return self._parse_classify_response(response.content[0].text)

    async def extract_attributes(self, text, doc_type, fields):
        if self.is_over_limit():
            return {}

        client = self._get_client()
        prompt = self._build_attribute_prompt(text[:3000], doc_type, fields)

        response = await client.messages.create(
            model=self.model,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )

        self._increment_count()
        try:
            return json.loads(response.content[0].text)
        except (json.JSONDecodeError, IndexError):
            return {}

    def _build_classify_prompt(self, text):
        types_str = ", ".join(self.known_types)
        return (
            "다음 문서를 분류해주세요.\n\n"
            "알려진 문서 유형: [{}]\n\n"
            "문서 내용:\n{}\n\n"
            'JSON으로 응답해주세요:\n'
            '{{"doc_type": "유형명", "confidence": 0.0~1.0, "keywords": ["핵심키워드들"]}}'
        ).format(types_str, text)

    def _build_attribute_prompt(self, text, doc_type, fields):
        fields_str = ", ".join(fields)
        return (
            "다음 {} 문서에서 아래 속성을 추출해주세요.\n\n"
            "추출할 속성: [{}]\n\n"
            "문서 내용:\n{}\n\n"
            "JSON으로 응답해주세요 (찾지 못한 속성은 null):"
        ).format(doc_type, fields_str, text)

    def _get_client(self):
        if self._client is None:
            import anthropic
            self._client = anthropic.AsyncAnthropic()
        return self._client

    def _parse_classify_response(self, response_text):
        try:
            data = json.loads(response_text)
            return LLMResult(
                doc_type=data.get("doc_type", "unknown"),
                confidence=float(data.get("confidence", 0.0)),
                keywords=data.get("keywords", []),
            )
        except (json.JSONDecodeError, ValueError):
            return LLMResult()
