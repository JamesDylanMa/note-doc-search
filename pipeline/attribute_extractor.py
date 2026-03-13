from __future__ import annotations

import re


class AttributeExtractor:
    def __init__(self, rules):
        self.rules = rules

    def extract(self, doc_type, text):
        type_rules = self.rules.get(doc_type)
        if not type_rules:
            return {}

        result = {}
        for field_name, field_rule in type_rules.items():
            value = self._extract_field(text, field_rule.get("patterns", []))
            if value:
                result[field_name] = value

        return result

    def _extract_field(self, text, patterns):
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                # 캡처 그룹이 있으면 group(1), 없으면 전체 매치 반환
                if match.lastindex:
                    return match.group(1).strip()
                return match.group(0).strip()
        return None

    @classmethod
    def from_yaml(cls, path):
        import yaml

        with open(path, "r", encoding="utf-8") as f:
            rules = yaml.safe_load(f)
        return cls(rules)
