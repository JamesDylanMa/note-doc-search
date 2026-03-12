from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass


@dataclass
class SearchHit:
    chunk_id: str
    doc_id: str
    score: float = 0.0
    text: str = ""
    page_num: int = 0
    highlight: str = ""


def rrf_merge(
    es_hits,
    milvus_hits,
    k=60,
    es_weight=1.0,
    milvus_weight=1.0,
):
    scores = defaultdict(float)
    hit_map = {}

    for rank, hit in enumerate(es_hits):
        scores[hit.chunk_id] += es_weight * (1.0 / (k + rank + 1))
        hit_map[hit.chunk_id] = hit

    for rank, hit in enumerate(milvus_hits):
        scores[hit.chunk_id] += milvus_weight * (1.0 / (k + rank + 1))
        if hit.chunk_id not in hit_map:
            hit_map[hit.chunk_id] = hit

    sorted_ids = sorted(scores.keys(), key=lambda cid: -scores[cid])

    result = []
    for cid in sorted_ids:
        hit = hit_map[cid]
        hit.score = scores[cid]
        result.append(hit)

    return result
