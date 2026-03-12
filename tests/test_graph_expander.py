import pytest
from search.graph_expander import GraphExpander, RelatedDoc


def test_build_expansion_query():
    query = GraphExpander.build_cypher_query(
        doc_ids=["D1", "D2"], min_score=0.7, limit=10
    )
    assert "SIMILAR_TO" in query
    assert "$top_doc_ids" in query


def test_parse_neo4j_results():
    mock_records = [
        {"doc_id": "D3", "score": 0.85, "via": "D1", "file_name": "test.pdf", "doc_type": "계약서"},
        {"doc_id": "D4", "score": 0.72, "via": "D2", "file_name": "test2.pdf", "doc_type": "보고서"},
    ]
    results = GraphExpander.parse_results(mock_records)
    assert len(results) == 2
    assert results[0].doc_id == "D3"
    assert results[0].similarity == 0.85
