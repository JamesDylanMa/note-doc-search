import pytest
from unittest.mock import patch
from graph.builder import GraphBuilder


def test_build_edges_groups_by_type():
    config = {
        "neo4j": {"uri": "bolt://localhost:7687", "user": "neo4j", "password": "pw"},
        "similarity": {"jaccard_threshold": 0.3},
    }
    builder = GraphBuilder(config)

    doc_keywords = {
        "D1": {"계약", "납기", "갑"},
        "D2": {"계약", "납기", "위약금"},
        "D3": {"설계", "도면"},
    }
    doc_types = {"D1": "계약서", "D2": "계약서", "D3": "설계도"}

    with patch.object(builder, "_insert_edges") as mock_insert:
        builder.build_edges(doc_keywords, doc_types)
        args = mock_insert.call_args[0][0]
        pair_ids = {(e[0], e[1]) for e in args}
        assert ("D1", "D2") in pair_ids or ("D2", "D1") in pair_ids
        assert ("D1", "D3") not in pair_ids
