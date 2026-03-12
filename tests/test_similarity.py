import pytest
from graph.similarity import jaccard_similarity, keyword_similarity_batch


def test_jaccard_identical():
    assert jaccard_similarity({"a", "b", "c"}, {"a", "b", "c"}) == 1.0


def test_jaccard_disjoint():
    assert jaccard_similarity({"a", "b"}, {"c", "d"}) == 0.0


def test_jaccard_partial():
    score = jaccard_similarity({"a", "b", "c"}, {"b", "c", "d"})
    assert 0.4 < score < 0.6


def test_jaccard_empty():
    assert jaccard_similarity(set(), set()) == 0.0


def test_keyword_similarity_batch():
    docs = {
        "D1": {"계약", "납기", "갑", "을"},
        "D2": {"계약", "납기", "위약금"},
        "D3": {"설계", "도면", "치수"},
    }
    results = keyword_similarity_batch(docs, threshold=0.3)
    pair_ids = {(r[0], r[1]) for r in results}
    assert ("D1", "D2") in pair_ids or ("D2", "D1") in pair_ids
