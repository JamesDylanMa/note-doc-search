from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ClassificationResult:
    doc_type: str = "unknown"
    confidence: float = 0.0
    method: str = "rule"
    matched_keywords: list = field(default_factory=list)
    all_scores: dict = field(default_factory=dict)


class KeywordClassifier:
    def __init__(self, rules):
        self.rules = rules

    def classify(self, text):
        text_lower = text.lower()
        best_type = "unknown"
        best_score = 0.0
        best_keywords = []
        all_scores = {}

        for doc_type, rule in self.rules.items():
            score, keywords = self._score(text_lower, rule)
            all_scores[doc_type] = score

            if score > best_score:
                best_score = score
                best_type = doc_type
                best_keywords = keywords

        threshold = self.rules.get(best_type, {}).get("threshold", 0.7)

        if best_score < threshold:
            return ClassificationResult(
                doc_type="unknown",
                confidence=best_score,
                method="rule",
                matched_keywords=best_keywords,
                all_scores=all_scores,
            )

        return ClassificationResult(
            doc_type=best_type,
            confidence=best_score,
            method="rule",
            matched_keywords=best_keywords,
            all_scores=all_scores,
        )

    def _score(self, text, rule):
        must_have = rule.get("must_have", [])
        boost = rule.get("boost", [])
        exclude = rule.get("exclude", [])

        must_matched = [kw for kw in must_have if kw in text]
        if not must_matched:
            return 0.0, []

        must_ratio = len(must_matched) / len(must_have) if must_have else 0

        boost_matched = [kw for kw in boost if kw in text]
        boost_ratio = len(boost_matched) / len(boost) if boost else 0

        exclude_matched = [kw for kw in exclude if kw in text]
        exclude_penalty = len(exclude_matched) * 0.2

        score = (must_ratio * 0.6) + (boost_ratio * 0.4) - exclude_penalty
        score = max(0.0, min(1.0, score))

        all_keywords = must_matched + boost_matched
        return score, all_keywords

    @classmethod
    def from_yaml(cls, path):
        import yaml

        with open(path, "r", encoding="utf-8") as f:
            rules = yaml.safe_load(f)
        return cls(rules)
