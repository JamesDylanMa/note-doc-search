from __future__ import annotations

from itertools import combinations


def jaccard_similarity(set_a, set_b):
    set_a, set_b = set(set_a), set(set_b)
    if not set_a and not set_b:
        return 0.0
    intersection = set_a & set_b
    union = set_a | set_b
    return len(intersection) / len(union)


def keyword_similarity_batch(doc_keywords, threshold=0.6):
    """문서 간 키워드 Jaccard 유사도를 배치 계산. threshold 이상만 반환."""
    results = []
    doc_ids = list(doc_keywords.keys())

    for id_a, id_b in combinations(doc_ids, 2):
        score = jaccard_similarity(doc_keywords[id_a], doc_keywords[id_b])
        if score >= threshold:
            results.append((id_a, id_b, score))

    return results
