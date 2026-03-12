import pytest
from llm.fallback import LLMFallback, LLMResult


@pytest.fixture
def fallback():
    return LLMFallback(
        model="claude-sonnet-4-20250514",
        daily_limit=100,
        known_types=["계약서", "시방서", "보고서"],
    )


def test_rate_limiter_tracks_calls(fallback):
    assert fallback.daily_count == 0
    fallback._increment_count()
    assert fallback.daily_count == 1


def test_rate_limiter_blocks_over_limit(fallback):
    fallback.daily_count = 100
    assert fallback.is_over_limit() is True


def test_rate_limiter_allows_under_limit(fallback):
    fallback.daily_count = 50
    assert fallback.is_over_limit() is False


def test_build_classify_prompt(fallback):
    prompt = fallback._build_classify_prompt("계약 관련 텍스트")
    assert "계약서" in prompt
    assert "시방서" in prompt
    assert "보고서" in prompt


def test_parse_classify_response(fallback):
    response = '{"doc_type": "계약서", "confidence": 0.85, "keywords": ["계약", "갑"]}'
    result = fallback._parse_classify_response(response)
    assert result.doc_type == "계약서"
    assert result.confidence == 0.85


def test_parse_invalid_response(fallback):
    result = fallback._parse_classify_response("invalid json")
    assert result.doc_type == "unknown"
    assert result.confidence == 0.0
