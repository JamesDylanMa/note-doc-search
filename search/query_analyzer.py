from __future__ import annotations

from dataclasses import dataclass, field


NL_MARKERS = ["찾아줘", "알려줘", "있는", "관련", "어떤", "무엇", "뭐"]


@dataclass
class QueryPlan:
    raw_query: str = ""
    keywords: list = field(default_factory=list)
    filters: dict = field(default_factory=dict)
    strategy: str = "HYBRID"


class QueryAnalyzer:
    def __init__(self, known_types=None, known_projects=None):
        self.known_types = known_types or []
        self.known_projects = known_projects or []

    def analyze(self, query):
        filters = self._detect_filters(query)
        keywords = self._extract_keywords(query, filters)
        strategy = self._decide_strategy(query, filters)

        return QueryPlan(
            raw_query=query,
            keywords=keywords,
            filters=filters,
            strategy=strategy,
        )

    def _detect_filters(self, query):
        filters = {}

        for doc_type in self.known_types:
            if doc_type in query:
                filters["doc_type"] = doc_type
                break

        for project in self.known_projects:
            if project in query:
                filters["project"] = project
                break

        return filters

    def _extract_keywords(self, query, filters):
        remaining = query
        for value in filters.values():
            remaining = remaining.replace(value, "")

        for marker in NL_MARKERS:
            remaining = remaining.replace(marker, "")

        tokens = [t.strip() for t in remaining.split() if len(t.strip()) >= 2]
        return tokens

    def _decide_strategy(self, query, filters):
        if filters:
            return "KEYWORD_FIRST"

        is_nl = any(marker in query for marker in NL_MARKERS)
        if is_nl:
            return "VECTOR_FIRST"

        return "HYBRID"
