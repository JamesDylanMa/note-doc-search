import pytest
from search.searcher import build_es_query


def test_build_es_query_keyword_first():
    query = build_es_query(
        keywords=["납기"],
        filters={"doc_type": "계약서", "project": "A프로젝트"},
        strategy="KEYWORD_FIRST",
    )
    assert query["query"]["bool"]["filter"][0]["term"]["doc_type"] == "계약서"
    assert query["query"]["bool"]["must"][0]["match"]["text"]["query"] == "납기"
    assert query["query"]["bool"]["must"][0]["match"]["text"]["analyzer"] == "nori_analyzer"


def test_build_es_query_hybrid():
    query = build_es_query(
        keywords=["반도체", "납기"],
        filters={},
        strategy="HYBRID",
    )
    assert "must" in query["query"]["bool"]
    assert "filter" not in query["query"]["bool"] or len(query["query"]["bool"].get("filter", [])) == 0


def test_build_es_query_with_highlight():
    query = build_es_query(keywords=["납기"], filters={}, strategy="HYBRID")
    assert "highlight" in query
    assert "text" in query["highlight"]["fields"]
