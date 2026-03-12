import pytest
from search.query_analyzer import QueryAnalyzer, QueryPlan


@pytest.fixture
def analyzer():
    known_types = ["계약서", "시방서", "보고서"]
    known_projects = ["A프로젝트", "B프로젝트"]
    return QueryAnalyzer(known_types=known_types, known_projects=known_projects)


def test_detect_keyword_filter(analyzer):
    plan = analyzer.analyze("A프로젝트 계약서")
    assert plan.filters.get("project") == "A프로젝트"
    assert plan.filters.get("doc_type") == "계약서"
    assert plan.strategy == "KEYWORD_FIRST"


def test_natural_language_query(analyzer):
    plan = analyzer.analyze("납기 지연 관련 조항을 찾아줘")
    assert plan.strategy == "VECTOR_FIRST"
    assert len(plan.keywords) > 0


def test_hybrid_query(analyzer):
    plan = analyzer.analyze("반도체 납기")
    assert plan.strategy == "HYBRID"


def test_keywords_extracted(analyzer):
    plan = analyzer.analyze("A프로젝트 계약서 납기")
    assert "납기" in plan.keywords
