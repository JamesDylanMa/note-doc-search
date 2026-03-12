import pytest
from search.merger import rrf_merge, SearchHit


def test_rrf_merge_basic():
    es_hits = [
        SearchHit(chunk_id="C1", doc_id="D1", score=10.0),
        SearchHit(chunk_id="C2", doc_id="D1", score=8.0),
        SearchHit(chunk_id="C3", doc_id="D2", score=5.0),
    ]
    milvus_hits = [
        SearchHit(chunk_id="C2", doc_id="D1", score=0.95),
        SearchHit(chunk_id="C4", doc_id="D3", score=0.90),
        SearchHit(chunk_id="C1", doc_id="D1", score=0.80),
    ]
    merged = rrf_merge(es_hits, milvus_hits, k=60)
    top_ids = [h.chunk_id for h in merged[:2]]
    assert "C1" in top_ids or "C2" in top_ids


def test_rrf_merge_empty_one_side():
    es_hits = [SearchHit(chunk_id="C1", doc_id="D1", score=10.0)]
    merged = rrf_merge(es_hits, [], k=60)
    assert len(merged) == 1
    assert merged[0].chunk_id == "C1"


def test_rrf_merge_both_empty():
    merged = rrf_merge([], [], k=60)
    assert len(merged) == 0
