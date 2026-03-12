import pytest
from pipeline.classifier import KeywordClassifier, ClassificationResult


@pytest.fixture
def classifier():
    rules = {
        "계약서": {
            "must_have": ["계약", "갑", "을"],
            "boost": ["납기", "위약금"],
            "exclude": ["시험"],
            "threshold": 0.7,
        },
        "보고서": {
            "must_have": ["보고", "결과"],
            "boost": ["분석", "결론"],
            "exclude": ["계약"],
            "threshold": 0.7,
        },
    }
    return KeywordClassifier(rules)


def test_classify_contract(classifier):
    text = "본 계약은 갑과 을 사이에 체결되며, 납기일은 12월입니다. 위약금 조항 포함."
    result = classifier.classify(text)
    assert result.doc_type == "계약서"
    assert result.confidence >= 0.7
    assert result.method == "rule"


def test_classify_report(classifier):
    text = "본 보고서는 A프로젝트 결과를 분석하고 결론을 도출합니다."
    result = classifier.classify(text)
    assert result.doc_type == "보고서"
    assert result.confidence >= 0.7
    assert result.method == "rule"


def test_classify_low_confidence(classifier):
    text = "일반적인 텍스트로 어떤 유형에도 해당하지 않습니다."
    result = classifier.classify(text)
    assert result.confidence < 0.7
    assert result.doc_type == "unknown"


def test_exclude_keyword_reduces_score(classifier):
    text = "계약 관련 시험 결과 보고서입니다. 갑과 을이 참석."
    result = classifier.classify(text)
    assert result.doc_type != "계약서" or result.confidence < 0.9


def test_classify_returns_keywords(classifier):
    text = "본 계약은 갑과 을 사이에 체결됩니다."
    result = classifier.classify(text)
    assert len(result.matched_keywords) > 0
