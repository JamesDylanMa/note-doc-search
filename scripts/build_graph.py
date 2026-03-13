"""유사도 그래프 배치 빌드. 야간 배치로 실행."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    cfg_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(cfg_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    from elasticsearch import Elasticsearch
    from graph.builder import GraphBuilder

    es_cfg = config["elasticsearch"]
    es = Elasticsearch("http://{}:{}".format(es_cfg["host"], es_cfg["port"]))

    # ES scroll로 모든 문서 조회
    doc_keywords = {}
    doc_types = {}

    resp = es.search(
        index=es_cfg["doc_index"],
        body={
            "query": {"match_all": {}},
            "size": 5000,
            "_source": ["doc_id", "keywords", "doc_type"],
        },
        scroll="2m",
    )

    scroll_id = resp.get("_scroll_id")
    hits = resp["hits"]["hits"]

    while hits:
        for hit in hits:
            src = hit["_source"]
            doc_keywords[src["doc_id"]] = set(src.get("keywords", []))
            doc_types[src["doc_id"]] = src.get("doc_type", "unknown")

        resp = es.scroll(scroll_id=scroll_id, scroll="2m")
        scroll_id = resp.get("_scroll_id")
        hits = resp["hits"]["hits"]

    # scroll 정리
    if scroll_id:
        try:
            es.clear_scroll(scroll_id=scroll_id)
        except Exception:
            pass

    logger.info("Loaded %d documents from ES", len(doc_keywords))

    builder = GraphBuilder(config)
    builder.build_edges(doc_keywords, doc_types)


if __name__ == "__main__":
    main()
